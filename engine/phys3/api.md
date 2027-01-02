# API of `phys3`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

3D rigid bodies: piles, characters, ragdolls, cars and triangle levels. The comment in [`package.blood`](package.blood) says how to begin. These are the 52 types and 165
functions of the package, in the namespace `phys3`.

| File | What it holds |
|---|---|
| `part` | Physics as a module of a game: components, storage and the systems that run it |
| `body` | What a game says about a body and its colliders |
| `car` | Cars: a body on wheels that are springs |
| `cut` | Cuts a solid with hollows into convex parts, because only convex things can move |
| `hold` | Picking up, carrying, dropping and throwing dynamic things with the solver's bounded grab |
| `joint_break` | Joints break after a step, in id order, so its live solver rows stay valid until it ends |
| `joints` | Joints: what ties two bodies together |
| `keep` | A space as bytes: `space.to_bytes()` writes down all of it, and `Space.from_bytes` brings it back |
| `linear` | The linear algebra that `math` lacks: symmetric matrices, rigid poses, and rotations that trust their quaternion to have unit length |
| `measure` | Numbers about a space, for tests, config and debug displays |
| `mesh` | Triangle worlds: meshes of any shape and height fields on a grid |
| `mover` | A character that a player steers |
| `paged_ground` | Bounded local meshes for a paged source |
| `problems` | What a space refuses, and what it says about it |
| `query` | Questions about a space: what a line meets, what a shape would meet, what is here and what is near |
| `shape` | The shapes a body can have, and the store of hulls, meshes and height fields behind them |
| `space` | A space of rigid bodies: what is in it, and how a game adds, moves and removes it |
| `step` | One step of a space, from the forces to the touches |
| `terrain` | Entity ground, cached in the physics part |
| `thickness` | Length inside solid colliders, including a line whose endpoints are inside them |

## `part.blood`: Physics as a module of a game: components, storage and the systems that run it

```blood
/// More colliders for the body of an entity, beside its `phys3.Collider` or without one: a hammer of a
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
    pub point: math.Vec3
    /// From `a` to `b`. Zero for `Ended` and for a sensor.
    pub normal: math.Vec3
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
    pub tie: sack.Store<Tie> = sack.Store.new()
    pub mover: sack.Store<Mover> = sack.Store.new()
    pub car: sack.Store<Car> = sack.Store.new()
    /// Gravity, the solver's settings, and every query.
    pub space: Space = Space {}
    /// What touched in the last step.
    pub bumps: Bumps = Bumps {}
    pub owners: Owners = Owners {}
    /// Lets a game share the step out over threads: see `begin_step`.
    pub crew: sack.Crew = sack.Crew.new()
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
/// `owners.near(space, t.pos, 3.0, phys3.Filter { mask: FOES }) { e, distance => health.edit(e) { mut h => h.left += 1.0 } }`
pub fn Owners.near(o: Owners, s: Space, at: math.Vec3, reach: f32, filter: Filter = Filter {}, f: (sack.Id, f32) -> ())

/// The nearest entity within `reach` of `at` for which `ok` answers true, and its distance. Ask for a mark
/// by its store: `owners.nearest(space, t.pos, 20.0, phys3.Filter {}) { e => keeper.has(e) }`.
///
/// A layer in the filter is quicker than a store in `ok`, because a hidden body is not looked at.
pub fn Owners.nearest(o: Owners, s: Space, at: math.Vec3, reach: f32, filter: Filter = Filter {}, ok: sack.Id -> bool) -> Option<(sack.Id, f32)>

/// Runs this module's systems in order: imports bodies, drives cars, solves bodies, then moves characters. A game calls it once from
/// `fixed_update`.
///
/// What the space refused goes to `cx.problems`, so the terminal and a test show it without being asked.
pub fn step(mut p: Part, mut transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx)

/// `step` with seconds of the game's own: half of `cx.time.dt` for slow motion, 0 to hold the picture. To
/// slow everything but one, give the others `phys3.Body { time: 0.3 }` and leave the one alone.
pub fn step_for(mut p: Part, mut transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx, seconds: f32)

/// The first half of `step`, for a game with a thousand bodies or more. All threads do the work between the
/// two halves:
///
/// ```blood
/// fn heavy_update(mut w: Town, mut cx: sack.Ctx, heavy: (mut Town) -> ()) {
/// phys3.begin_step(mut w.phys, w.transform, mut cx)
/// heavy(mut w)
/// phys3.end_step(mut w.phys, mut w.transform, mut cx)
/// }
/// ```
///
/// The bodies end up where `step` puts them, to the last bit, on any number of threads. Without
/// `heavy(mut w)` it all happens on one, in `end_step`. A game calls `step` or the two halves, and
/// `cx.problems` says so when it does both.
///
/// Between the two halves a game may use `w.phys.space`, for a ray or a kick, and nothing else: transforms and
/// `phys3.Body` still say what was before the step, and `end_step` writes over them. `cx.problems` names whoever
/// writes there.
pub fn begin_step(mut p: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx)

/// `begin_step` with seconds of the game's own, as in `step_for`.
pub fn begin_step_for(mut p: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx, seconds: f32)

/// The second half of `step`: does what is left of the work, writes back where everything is, and moves the
/// movers. It writes over whatever was written into a transform or a `phys3.Body` since `begin_step`. A
/// `phys3.Mover` without a body walks from where its transform is now.
pub fn end_step(mut p: Part, mut transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx)

/// Moves every body by one step and writes transforms and velocities back.
pub fn simulate(
    mut space: Space, mut owners: Owners, mut bumps: Bumps, mut transform: sack.Store<sack.Transform3>, mut body: sack.Store<Body>,
    collider: sack.Store<Collider>, colliders: sack.Store<Colliders>, tie: sack.Store<Tie>, mut car: sack.Store<Car>, seconds: f32,
)

/// Brings into the space what the game added and changed.
pub fn take_in(
    mut space: Space, mut owners: Owners, transform: sack.Store<sack.Transform3>, body: sack.Store<Body>,
    collider: sack.Store<Collider>, colliders: sack.Store<Colliders>, tie: sack.Store<Tie>, seconds: f32,
)

/// Does what is left of the step. That is nothing after `heavy(mut w)`, and all of it without.
pub fn solve(mut space: Space)

/// Writes back where everything is and what touched.
pub fn give_back(space: Space, mut owners: Owners, mut bumps: Bumps, mut transform: sack.Store<sack.Transform3>, mut body: sack.Store<Body>)

/// Moves every character. It runs after the bodies, so a mover rides on what just moved.
pub fn walk(mut space: Space, mut owners: Owners, mut mover: sack.Store<Mover>, mut transform: sack.Store<sack.Transform3>, body: sack.Store<Body>, seconds: f32)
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

/// A rigid body. In a world it stands beside a `sack.Transform3` and a `phys3.Collider`.
@derive(Copy, Eq, sack.Component)
pub struct Body {
    pub kind: Kind = Kind.Dynamic
    /// Metres a second, of its centre of mass. The step writes it back, and a game may set it at any time.
    pub velocity: math.Vec3 = math.Vec3.ZERO
    /// The axis it turns around, as long as its speed in radians a second. The step writes it back.
    pub spin: math.Vec3 = math.Vec3.ZERO
    /// How strongly gravity pulls it: 0 floats, 1 falls as the space says.
    pub gravity: f32 = 1.0
    /// How fast it loses speed by itself, per second.
    pub drag: f32 = 0.0
    /// How fast it loses spin by itself, per second.
    pub spin_drag: f32 = 0.0
    /// Its mass in kilograms. `None` takes it from the colliders and their density.
    pub mass: Option<f32> = Option.None
    /// It never turns.
    pub upright: bool = false
    /// It is also kept from passing through other moving bodies, which costs more. Every body is kept
    /// from passing through fixed and kinematic ones.
    pub bullet: bool = false
    /// It may fall asleep when it rests.
    pub may_sleep: bool = true
    /// How fast time runs for it: 1 is normal, 0.25 is slow motion and 0 stands still. `velocity` stays
    /// its own, so a body at 0.25 with a velocity of 8 gets 2 metres further in a second. Others feel it
    /// as heavier, by 1 over the square: 16 times at 0.25.
    pub time: f32 = 1.0
    /// Off, it is out of the space: nothing touches it, no query sees it, and it does not move. It keeps
    /// its place, its velocity and its joints for when it comes back.
    pub enabled: bool = true
}

/// A body that nothing moves.
pub fn Body.fixed() -> Body

/// A body that moves at `velocity` whatever it meets.
pub fn Body.kinematic(velocity: math.Vec3) -> Body

/// The outline of a body, what it is made of and what it meets. A body can carry several.
@derive(Copy, Eq, sack.Component)
pub struct Collider {
    pub shape: Shape
    /// Where the shape is on the body.
    pub at: Pose = Pose {}
    /// Kilograms in a cubic metre. Water has 1000.
    pub density: f32 = 1000.0
    /// 0 is ice. Two surfaces meet at the square root of the product. A box just holds on a slope of
    /// `atan(friction)`.
    pub friction: f32 = 0.6
    /// 0 stops dead and 1 bounces back at full speed. The livelier of two surfaces counts.
    pub bounce: f32 = 0.0
    /// The slope a ball just rests on, as the `tan` of its angle.
    pub rolling: f32 = 0.0
    /// What slows a ball that spins on the spot, as a fraction of its radius.
    pub torsion: f32 = 0.0
    /// The layers it is on, one bit each.
    pub layer: u32 = 1
    /// The layers it meets. Two colliders meet when each one's mask holds a layer of the other.
    pub mask: u32 = 0xffff_ffff
    /// It pushes nothing and only reports what is inside it.
    pub sensor: bool = false
}

/// A collider with this shape and everything else at its default.
pub fn Collider.of(shape: Shape) -> Collider

/// Everything within `radius` of the line from `a` to `b` on the body: an arm, a beam with round ends.
pub fn Collider.capsule_between(a: math.Vec3, b: math.Vec3, radius: f32) -> Collider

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
@derive(Copy, Eq, Show, sack.Saved)
pub struct BodyId {
    // private state
}

/// Names a collider in a space. It lasts as long as the collider.
@derive(Copy, Eq, Show, sack.Saved)
pub struct ColliderId {
    // private state
}

/// Names a joint in a space. It lasts as long as the joint.
@derive(Copy, Eq, Show, sack.Saved)
pub struct JointId {
    // private state
}

/// How the solver works. The defaults suit things from 5 cm to 10 m.
@derive(Copy, Eq)
pub struct Config {
    /// How many short steps make up one step. More makes stacks and joints stiffer.
    pub substeps: u32 = 4
    /// Under a heavy load, such as a tall tower or a rock on a crate, the bodies that touch each other there take
    /// twice or four times `substeps` by themselves, up to this many, for as long as the load is there. The same
    /// number as `substeps` turns that off.
    pub most_substeps: u32 = 16
    /// How stiff contacts are at most, in oscillations a second. An ordinary one makes 0.8284 of them in a
    /// step, which is 49.7 at 60 steps a second. Under a heavy load it gets stiffer, up to 0.2071 in a
    /// substep: 99.4 with 8 substeps. Above that small stacks start to rock by themselves.
    pub contact_hertz: f32 = 120.0
    pub contact_damping: f32 = 10.0
    /// The same for joints, where a quarter is the most that counts.
    pub joint_hertz: f32 = 120.0
    pub joint_damping: f32 = 2.0
    /// Joints hold exactly, which takes time in a crowd. The ragdolls beyond this many joints are held by springs, and their
    /// joints open by a few centimetres in a hard fall. A person has ten. Where a heavy load asks for more substeps, fewer are
    /// exact. It never concerns what springs do badly: long chains, cranes, motors, slides and glue.
    pub exact_joints: u32 = 40
    /// An overlap is pushed out no faster than this, in metres a second.
    pub push_out: f32 = 3.0
    /// Slower impacts do not bounce.
    pub bounce_above: f32 = 1.0
    /// Contacts are found this far before surfaces meet.
    pub margin: f32 = 0.02
    /// A body slower than this may fall asleep, in metres a second. So may one that is up to three times
    /// faster and stays within 8 mm of one place, such as a box that rocks on a bump.
    pub sleep_below: f32 = 0.05
    /// After this many seconds.
    pub sleep_after: f32 = 0.5
    pub continuous: bool = true
    pub sleeping: bool = true
}
```

## `car.blood`: Cars: a body on wheels that are springs

```blood
/// How a car drives. Change one number at a time and drive a lap.
@derive(Copy, Eq, sack.Dump)
pub struct CarFeel {
    /// How stiff it sits on its wheels, in bounces a second. 1.2 floats, 1.8 is a family car, 3 a racer.
    pub spring: f32 = 1.8
    /// How soon the bouncing dies: 0.2 wallows, 0.5 is calm, 1 does not bounce.
    pub damping: f32 = 0.5
    /// How well the tyres hold: 0.3 is ice, 0.9 a wet road, 1.3 a dry one, 2 an arcade.
    pub grip: f32 = 1.3
    /// How hard it speeds up at full throttle, in metres a second squared. 4 is ordinary, 10 is fierce.
    pub power: f32 = 6.0
    /// How far the front wheels turn, in radians. Less at speed: half of it at 20 m/s.
    pub steering: f32 = 0.6
}

/// One wheel of a car.
@derive(Copy, sack.Dump)
pub struct Wheel {
    /// The top of its spring, on the body.
    pub pos: math.Vec3
    pub radius: f32 = 0.35
    /// How far the spring lets it down.
    pub travel: f32 = 0.3
    pub steers: bool = false
    pub drives: bool = true
    /// How far the wheel hangs below `pos` now, how far it has turned, and what it stands on, for drawing.
    pub drop: f32 = 0.0
    pub turned: f32 = 0.0
    pub ground: Option<BodyId> = .None
    /// How much of its grip it uses. From 1 on it slides, for smoke and sound.
    pub slip: f32 = 0.0
    /// The current steering angle, written by the drive, for drawing.
    pub steering: f32 = 0.0
}

/// A car on an entity with a dynamic body. Set its controls; `phys3.step` drives it and retains its wheels.
/// Without a Part, set `body` and call `space.drive` before each space step instead.
/// While fine paged ground holds its body, speed and wheel data remain the last safe sample; controls can change.
/// They resume with the required ground, without storing wheel forces or extra rotation during the wait.
@derive(sack.Component)
pub struct Car {
    /// For a bare Space only. A Part finds the entity's body itself on each step.
    pub body: BodyId = NO_BODY
    pub feel: CarFeel = CarFeel {}
    pub wheels: Vec<Wheel> = []
    /// From -1, backwards, to 1.
    pub throttle: f32 = 0.0
    /// From -1, left, to 1, right.
    pub steer: f32 = 0.0
    /// From 0 to 1.
    pub brake: f32 = 0.0
    /// How fast it goes forward, in metres a second.
    pub speed: f32 = 0.0
}

/// The dimensions for `Car.four`. Leave `body` out when the car belongs to a Part.
@derive(Copy)
pub struct FourWheels {
    pub half: math.Vec3
    pub radius: f32 = 0.35
    /// Only for a bare Space, whose caller drives the car explicitly.
    pub body: BodyId = NO_BODY
}

/// A car with four wheels. `half` is from the middle to a wheel: to the side, down to the
/// springs, and to the front. The front is `+Z`, as for a model, and the front wheels steer. They come first, the left one before
/// the right one. Add it to `part.car`; only a bare Space needs the optional `body`.
pub fn Car.four(size: FourWheels) -> Car

/// The wheel's world transform, including suspension, steering and rolling. Its axle is X.
/// `local` places a rim, tyre or another model part relative to the wheel; the chassis's scale is retained.
pub fn Wheel.pose(w: Wheel, chassis: sack.Transform3, local: sack.Transform3 = sack.Transform3 {}) -> sack.Transform3

/// Drives the cars after their bodies have entered the space, with the time of this step.
pub fn drive_cars(mut space: Space, mut owners: Owners, mut car: sack.Store<Car>, body: sack.Store<Body>, seconds: f32)

/// Lets the wheels carry, drive and steer the car in the next step. Call it once before each
/// `space.step(dt)` with the same `dt`. A car that rests with its hands off falls asleep like any body. One body has one `Car`, with all
/// of its wheels.
pub fn Space.drive(mut s: Space, mut car: Car, dt: f32)
```

## `cut.blood`: Cuts a solid with hollows into convex parts, because only convex things can move

```blood
/// How finely `cut_convex` works.
@derive(Copy, Eq)
pub struct CutRules {
    /// Cubes along the longest side. Edges are off by up to half a cube.
    pub detail: u32 = 24
    /// No more parts than this.
    pub most: u32 = 16
    /// A part is good when the air inside its hull is less than this share of the whole solid.
    pub air: f32 = 0.02
}

/// Cuts a closed surface into convex parts. Each part is a cloud of corners for `Space.hull_around` or
/// `Space.add_parts`. Empty when the surface holds nothing. This is work for loading time: a model of
/// some thousand triangles takes some milliseconds.
pub fn cut_convex(points: [math.Vec3], triangles: [(u32, u32, u32)], rules: CutRules = CutRules {}) -> Vec<Vec<math.Vec3>>

/// Gives a body one collider for each part, all like `like` but for the shape. Returns how many it could
/// add. The parts of one body never collide with each other.
pub fn Space.add_parts(mut s: Space, body: BodyId, parts: [Vec<math.Vec3>], like: Collider) -> u64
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
pub fn Hold.pick_nearest<C>(mut h: Hold, mut p: Part, from: math.Vec3, target: math.Vec3, candidates: sack.Store<C>, ok: C -> bool) -> Option<sack.Id>

/// Moves the grab target before physics. A gap above `distance` for `wait` seconds releases a stuck thing.
/// Missing, disabled or changed bodies, a lost grab and invalid hand data release at once.
pub fn Hold.update(mut h: Hold, mut p: Part, target: math.Vec3, time: sack.Time)

/// Lets go with gravity and motion intact. Removes the helper's hook as well as the grab.
pub fn Hold.drop(mut h: Hold, mut p: Part)

/// Lets go, then adds a world impulse in newton seconds. Existing motion stays.
pub fn Hold.throw(mut h: Hold, mut p: Part, impulse: math.Vec3)
```

## `joint_break.blood`: Joints break after a step, in id order, so its live solver rows stay valid until it ends

```blood
/// A joint that broke in the last step. Its id no longer names a live joint.
@derive(Copy)
pub struct Broken { pub joint: JointId, pub a: BodyId, pub b: BodyId, pub force: f32 }

/// Takes the broken joints of the last step once. The next step replaces this list too.
pub fn Space.take_broken(mut s: Space) -> Vec<Broken>
```

## `joints.blood`: Joints: what ties two bodies together

```blood
/// What a joint allows.
@derive(Copy, Eq, Show, sack.Dump)
pub enum JointKind {
    /// Pins two points together and lets the bodies turn in every way.
    Ball
    /// Pins two points together and lets the bodies turn around one axis. A door, a wheel.
    Hinge
    /// Lets the second body slide along a line of the first, without turning. A lift, a piston.
    Slider
    /// Holds the two bodies together.
    Weld
    /// Swings inside a cone around the axis, and twists around it between limits. For ragdolls.
    Cone
    /// Keeps two points a length apart, or between limits. With a spring it may give way.
    Distance
    /// Pulls a point of the second body to a place in the world, with bounded force.
    Grab
}

/// How far a joint may move: radians for a hinge and for the twist of a cone, metres for a slider.
@derive(Copy, Eq, sack.Dump)
pub struct Limit { pub lo: f32, pub hi: f32 }

/// Drives a joint at `speed` with at most `strength`: radians a second and newton metres for a hinge,
/// metres a second and newtons for a slider.
@derive(Copy, Eq, sack.Dump)
pub struct Motor { pub speed: f32, pub strength: f32 }

/// Makes a joint give. `hertz` is its frequency and `damping` 1 stops it without swinging.
@derive(Copy, Eq, sack.Dump)
pub struct Spring { pub hertz: f32, pub damping: f32 }

/// A bounded motor that returns towards `at`, with the frequency and damping of a spring.
@derive(Copy, Eq, sack.Dump)
pub struct Aim { pub at: f32, pub hertz: f32, pub damping: f32, pub strength: f32 }

/// A joint, before it is put between two bodies with `Space.join`. The anchors are in each body's own
/// frame. `Space.join_at` works them out from a point in the world.
@derive(Copy, Eq, sack.Dump)
pub struct Joint {
    pub kind: JointKind
    pub anchor_a: math.Vec3 = math.Vec3.ZERO
    pub anchor_b: math.Vec3 = math.Vec3.ZERO
    /// The line of a hinge, a slider or a cone, in the frame of the first body.
    pub axis: math.Vec3 = math.Vec3.Y
    /// How the second body is turned against the first when the joint reads 0.
    pub rotation: math.Quat = math.Quat.IDENTITY
    /// The rest length of a distance joint, in metres.
    pub length: f32 = 1.0
    pub limit: Option<Limit> = Option.None
    /// The half angle of a cone, in radians.
    pub swing: f32 = 0.5
    pub motor: Option<Motor> = Option.None
    pub aim: Option<Aim> = Option.None
    pub spring: Option<Spring> = Option.None
    /// Where a grab pulls to, in the world.
    pub target: math.Vec3 = math.Vec3.ZERO
    /// The most force a grab uses, and the most torque when `facing` is set.
    pub strength: f32 = 1000.0
    /// A grab's wished rotation in the world. `None` lets the body turn freely.
    pub facing: Option<math.Quat> = Option.None
    /// Breaks after a step whose peak point force exceeds this many newtons. `None` never breaks.
    pub break_force: Option<f32> = Option.None
    /// How hard the joint rubs: newton metres against turning, newtons against sliding. A ragdoll needs
    /// some, or its limbs swing for ever.
    pub friction: f32 = 0.0
    /// Whether the two bodies still collide with each other.
    pub collide: bool = false
}

/// A point that holds and lets the bodies turn in every way.
pub fn Joint.ball(anchor_a: math.Vec3 = math.Vec3.ZERO, anchor_b: math.Vec3 = math.Vec3.ZERO) -> Joint

/// A rod between two local anchors. `.limited(0.0, length)` makes a rope that can go slack.
pub fn Joint.distance(anchor_a: math.Vec3, anchor_b: math.Vec3, length: f32) -> Joint

/// Pulls `anchor_b` towards `target`, with at most `strength`. Set `facing` to hold a world rotation too.
pub fn Joint.grab(anchor_b: math.Vec3, target: math.Vec3, strength: f32) -> Joint

/// A hinge that pins two points together and turns around `axis` of the first body.
pub fn Joint.hinge(axis: math.Vec3, anchor_a: math.Vec3 = math.Vec3.ZERO, anchor_b: math.Vec3 = math.Vec3.ZERO) -> Joint

/// A slide along `axis` of the first body.
pub fn Joint.slider(axis: math.Vec3, anchor_a: math.Vec3 = math.Vec3.ZERO, anchor_b: math.Vec3 = math.Vec3.ZERO) -> Joint

/// Glue.
pub fn Joint.weld(anchor_a: math.Vec3 = math.Vec3.ZERO, anchor_b: math.Vec3 = math.Vec3.ZERO) -> Joint

/// A shoulder: it swings up to `swing` radians away from `axis` of the first body.
pub fn Joint.cone(axis: math.Vec3, swing: f32, anchor_a: math.Vec3 = math.Vec3.ZERO, anchor_b: math.Vec3 = math.Vec3.ZERO) -> Joint

/// The same joint that moves only between `lo` and `hi`.
pub fn Joint.limited(j: Joint, lo: f32, hi: f32) -> Joint

/// The same joint with a motor.
pub fn Joint.driven(j: Joint, speed: f32, strength: f32) -> Joint

/// Drives a hinge or slider towards `at`, using at most `strength` newton metres or newtons.
pub fn Joint.aimed(j: Joint, at: f32, hertz: f32, damping: f32, strength: f32) -> Joint

/// Lets a joint break when its point force exceeds `force` newtons. Pure torque does not count.
pub fn Joint.breaks(j: Joint, force: f32) -> Joint

/// Gives a distance joint, hinge, slider or grab a spring. The hinge and slider return towards position 0.
pub fn Joint.sprung(j: Joint, hertz: f32, damping: f32) -> Joint

/// Ties `b` to `a`. A grab does not use `a`, which can then be any other body.
///
/// It ties nothing, the id names nothing, and `problems()` says why, when an id is stale, when both are the
/// same body, when neither can move, or when a number in `spec` is out of range.
pub fn Space.join(mut s: Space, a: BodyId, b: BodyId, spec: Joint) -> JointId

/// Ties `b` to `a` at the point `at` in the world, the way the two stand now. The anchors, the axis and the
/// rotation of `spec` are worked out: its `axis` is read as a direction in the world.
///
/// `space.join_at(post, door, at, phys3.Joint.hinge(math.Vec3.Y).limited(0.0, 1.6))`
pub fn Space.join_at(mut s: Space, a: BodyId, b: BodyId, at: math.Vec3, spec: Joint) -> JointId

/// A hinge at the point `at` in the world, around `axis` in the world, where both bodies are now.
pub fn Space.hinge(mut s: Space, a: BodyId, b: BodyId, at: math.Vec3, axis: math.Vec3) -> JointId

/// Lets `b` slide against `a` along `axis`, a direction in the world, from where both are now.
pub fn Space.slide(mut s: Space, a: BodyId, b: BodyId, at: math.Vec3, axis: math.Vec3) -> JointId

/// Holds two bodies together the way they stand now.
pub fn Space.glue(mut s: Space, a: BodyId, b: BodyId) -> JointId

/// Every joint there is, in the order of their places.
pub fn Space.joints(s: Space) -> Vec<JointId>

/// Whether `id` still names a joint. It ends when either body is removed.
pub fn Space.has_joint(s: Space, id: JointId) -> bool

/// Takes a joint out. Does nothing when it is already gone.
pub fn Space.unjoin(mut s: Space, id: JointId)

/// Changes a joint: `space.retune(id) { mut j => j.motor = .Some(phys3.Motor { speed: 3.0, strength: 50.0 }) }`.
pub fn Space.retune(mut s: Space, id: JointId, change: (mut Joint) -> ())

/// How far a joint has moved: the angle of a hinge, the distance along the line of a slider, the twist of a
/// cone, or the length of a distance joint. An angle is between minus and plus half a turn. 0 when the joint is gone.
pub fn Space.joint_position(s: Space, id: JointId) -> f32

/// How far a cone's axis leans, in radians. 0 when the joint is gone.
pub fn Space.joint_lean(s: Space, id: JointId) -> f32

/// How far a joint is from where it should be, in metres.
pub fn Space.joint_error(s: Space, id: JointId) -> f32

/// How hard a joint held in the last substep, as a point force. `.breaks(force)` checks peaks too.
pub fn Space.joint_load(s: Space, id: JointId) -> f32

/// How far a joint is outside its limit, in the units of `joint_position`, or a cone's axis outside its
/// swing. 0 without a limit.
pub fn Space.joint_beyond(s: Space, id: JointId) -> f32
```

## `keep.blood`: A space as bytes: `space.to_bytes()` writes down all of it, and `Space.from_bytes` brings it back

```blood
/// Bytes that are being read. `short` says that they ended too early. What is read after that is zero.
pub struct Source {
    // private state
}

/// A struct is kept field by field, and an enum without payloads by the number of its variant.
pub fn derive_keep(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }

/// All of a space as bytes: bodies, shapes, joints, contacts, meshes and what fell asleep. Read them
/// back with `Space.from_bytes` in a program of the same version.
pub fn Space.to_bytes(s: Space) -> Vec<u8>

/// Why bytes are not a space.
@derive(Eq, Show)
pub struct BadBytes { pub why: str }

/// The whole message.
pub fn BadBytes.text(e: BadBytes) -> str

/// The space that was written with `to_bytes`. It goes on bit for bit, and takes the same ids. It fails,
/// and says why, for bytes of something else, of another version, or with damage.
pub fn Space.from_bytes(bytes: [u8]) -> Space fails { BadBytes }
```

## `linear.blood`: The linear algebra that `math` lacks: symmetric matrices, rigid poses, and rotations that trust their quaternion to have unit length

```blood
/// A position and a rotation: where a rigid thing is.
@derive(Copy, Eq, sack.Dump)
pub struct Pose {
    pub pos: math.Vec3 = math.Vec3.ZERO
    pub rotation: math.Quat = math.Quat.IDENTITY
}

/// A pose at `pos`, turned by `rotation`.
pub fn Pose.at(pos: math.Vec3, rotation: math.Quat = math.Quat.IDENTITY) -> Pose

/// Takes a point from this pose's own frame to the world.
pub fn Pose.to_world(p: Pose, v: math.Vec3) -> math.Vec3

/// Takes a point from the world to this pose's own frame.
pub fn Pose.to_local(p: Pose, v: math.Vec3) -> math.Vec3

/// Turns a direction of this pose's own frame to the world, without moving it.
pub fn Pose.turn(p: Pose, v: math.Vec3) -> math.Vec3

/// Turns a direction of the world to this pose's own frame.
pub fn Pose.turn_back(p: Pose, v: math.Vec3) -> math.Vec3

/// An axis-aligned box in space, for finding what may touch. Unlike `math.Aabb`, its tests do not
/// check for empty or non-finite boxes.
@derive(Copy, Eq)
pub struct Bounds {
    pub min: math.Vec3
    pub max: math.Vec3
}

/// The box with this middle and these half sizes.
pub fn Bounds.around(center: math.Vec3, half: math.Vec3) -> Bounds

/// The smallest box around both.
pub fn Bounds.join(a: Bounds, b: Bounds) -> Bounds

/// The box, larger by `margin` on every side.
pub fn Bounds.grown(a: Bounds, by: f32) -> Bounds

/// Whether two boxes share a point.
pub fn Bounds.overlaps(a: Bounds, b: Bounds) -> bool

/// Whether `b` lies inside `a`.
pub fn Bounds.contains(a: Bounds, inner: Bounds) -> bool

/// The middle.
pub fn Bounds.center(a: Bounds) -> math.Vec3
```

## `measure.blood`: Numbers about a space, for tests, config and debug displays

```blood
/// How well a space holds together at this moment.
@derive(Copy)
pub struct Measure {
    /// Dynamic bodies that are awake.
    pub awake: u64 = 0
    /// Pairs of colliders that are near each other, asleep ones included.
    pub pairs: u64 = 0
    /// Contact points.
    pub contacts: u64 = 0
    /// The deepest overlap in metres, as the last step found it. 0 when nothing overlaps.
    pub overlap: f32 = 0.0
    /// The average over all contact points that overlap.
    pub mean_overlap: f32 = 0.0
    /// The widest gap in any joint, in metres.
    pub joint_error: f32 = 0.0
    /// Energy of motion, in joules.
    pub kinetic: f32 = 0.0
    /// Energy of height above 0, in joules.
    pub potential: f32 = 0.0
    pub momentum: math.Vec3 = math.Vec3.ZERO
    /// About the origin.
    pub angular_momentum: math.Vec3 = math.Vec3.ZERO
}

/// Measures the space as it is now.
pub fn Space.measure(s: Space) -> Measure
```

## `mesh.blood`: Triangle worlds: meshes of any shape and height fields on a grid

```blood
/// Triangles that share corners, for levels and other things that stay in place.
pub struct Mesh {
    pub bounds: Bounds
    // private state
}

/// Builds a mesh. `triangles` holds three corners each, anticlockwise seen from the solid's outside.
/// Corners at the same place are joined, and triangles without an area are left out. `None` when no
/// triangle is left or a corner does not exist.
pub fn Mesh.from_triangles(points: [math.Vec3], triangles: [(u32, u32, u32)]) -> Option<Mesh>

/// Builds a mesh from a list of corners in threes, the way model files keep them.
pub fn Mesh.from_indices(points: [math.Vec3], indices: [u32]) -> Option<Mesh>

/// Builds a mesh whose triangles are solid from both sides, for a sheet, a fence or a model whose
/// triangles do not all face outward. It holds every triangle twice, so it costs twice the memory. Give a
/// closed solid to `from_triangles` instead: there, something that got inside is pushed out.
pub fn Mesh.both_sides(points: [math.Vec3], triangles: [(u32, u32, u32)]) -> Option<Mesh>

/// Ground on a grid: one height per grid point, `+Y` up, centred on its own origin.
pub struct Field {
    pub bounds: Bounds
    // private state
}

/// Builds a height field. `heights` holds `across` heights along `X` for each of the rows along `Z`.
/// `cell` is the distance between grid points. `None` when the grid has fewer than two points a side
/// or the heights do not fill it.
pub fn Field.from_heights(heights: [f32], across: u64, cell: f32) -> Option<Field>
```

## `mover.blood`: A character that a player steers

```blood
/// A walking character. Set `velocity` and call `Space.walk` once after each step. The game also adds
/// gravity to `velocity` while the mover is not `grounded`, so it decides how a jump feels.
///
/// It stands upright and does not turn. What falls on it lands on it, sensors and rays notice it, and other
/// movers walk into it. It pushes bodies with at most `strength`. What carries it takes it along. On something loose a heavy thing
/// that hits it also moves it, as it would a box. `kick`, `add_force` and `set_velocity` do nothing to its `stand_in`. To throw
/// somebody, as a blast does, set `velocity`.
@derive(Copy, sack.Component)
pub struct Mover {
    /// A capsule or a ball.
    pub shape: Shape = Shape.capsule(height: 1.8, radius: 0.3)
    /// Where it wants to go, in metres a second. The walk takes away what a wall or a floor stopped.
    pub velocity: math.Vec3 = math.Vec3.ZERO
    /// The steepest slope it can walk up and stand on, in radians.
    pub steepest: f32 = 0.85
    /// The highest step it climbs without a jump.
    pub step_up: f32 = 0.35
    /// How far it follows the ground down, so it does not hop off slopes and steps.
    pub follow_down: f32 = 0.35
    /// The most force it puts on a dynamic body in its way, in newtons. A person manages about 500, which
    /// slides a crate of 80 kg on wood.
    pub strength: f32 = 500.0
    /// Kilograms. On something loose, such as a crate, a boat or a bridge, it is like a box of this mass that does not tip
    /// over. It counts for at most a hundred times the mass of what is under its feet. With 0 it presses on nothing and is still
    /// carried. Only a `solid` one weighs anything.
    pub mass: f32 = 80.0
    pub layer: u32 = 1
    pub mask: u32 = 0xffff_ffff
    /// Bodies, sensors and other movers see it. Off, it is a ghost that still walks on the ground.
    pub solid: bool = true
    /// Written by the walk: it stands on something it can walk on.
    pub grounded: bool = false
    /// Written by the walk: out of the ground it stands on, or zero.
    pub ground: math.Vec3 = math.Vec3.ZERO
    /// Written by the walk: out of the wall it ran into, or zero.
    pub wall: math.Vec3 = math.Vec3.ZERO
    /// Written by the walk: it hit its head.
    pub ceiling: bool = false
    /// Written by the walk: the body it stands on, which carries it along.
    pub stands_on: Option<BodyId> = Option.None
    /// Written by the walk: the body that others see in its place, while it is `solid`. It is kinematic, and dynamic while
    /// the mover stands on something loose. Then its steps and landings are touches too, see `Space.touches`. Remove it from the space
    /// together with the mover. In a world that happens by itself.
    pub stand_in: Option<BodyId> = Option.None
}

/// A character with this outline.
pub fn Mover.of(shape: Shape) -> Mover

/// How far the ground is below the place of a mover that stands on it. That place is the middle of its body, and the place of a
/// character from a file is between its feet: `f.feet = m.feet()` puts a `figure.Figure` on the ground, also when it crouches.
/// Something light that is loose carries it up to 8 mm deeper.
pub fn Mover.feet(m: Mover) -> f32

/// Moves a character that stands at `pos` by one step and answers where it is then. `pos` is the middle of
/// its shape, and up is `+Y`.
///
/// It rides on what it stands on, slides along walls, climbs steps up to `step_up`, and pushes dynamic
/// bodies out of its way. A mover that rises, because the game made it jump, leaves the ground.
///
/// While it is `solid`, a body of the space stands where it stands, so that others see it. See `Mover.stand_in`.
pub fn Space.walk(mut s: Space, mut m: Mover, pos: math.Vec3, dt: f32) -> math.Vec3

/// Makes a mover lower or taller, with its feet where they are: 1.1 to crouch, 1.8 to stand up. Answers
/// where it is then. Without room above it nothing changes, and `m.shape` stays as it was.
///
/// `t.pos = space.set_height(mut m, t.pos, 1.1)`
pub fn Space.set_height(s: Space, mut m: Mover, pos: math.Vec3, height: f32) -> math.Vec3
```

## `paged_ground.blood`: Bounded local meshes for a paged source

```blood
/// Whether this entity's body or mover was held for fine ground in the last completed physics step.
/// This distinguishes a file wait from rest or a wall. It stays the same through a snapshot;
/// an ordinary terrain game and an entity that was not held in that step return false.
pub fn Part.waiting_on_pages(p: Part, e: sack.Id) -> bool

/// Keeps fine paged ground solid before `step` or `begin_step`, through the same Transform3 as `follow` and `ground.show`.
/// It commits queued strokes first, reserves pins before allocating, and holds missing ground safely.
/// First-time streaming builds at most two chunks per source; a committed stroke refreshes all changed live chunks together.
/// Ordinary Terrain keeps `stand_on(land, transform)` and its read-only borrow. Call this once before every fixed physics step.
/// With `step_for` or `begin_step_for`, pass those same seconds as the third argument. Call after authored moves and before car queries.
pub fn Part.stand_on_pages<G: sack.PagedGround + std.Storable>(mut p: Part, mut ground: sack.Store<G>, transform: sack.Store<sack.Transform3>, seconds: f32 = sack.TICK)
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

/// Wraps points in a convex hull and adds it, to use as `Shape.Hull { id }`. `None` when the points hold
/// no solid, and `problems()` says why.
pub fn Space.hull_around(mut s: Space, cloud: [math.Vec3]) -> Option<HullId>
```

## `query.blood`: Questions about a space: what a line meets, what a shape would meet, what is here and what is near

```blood
/// What a ray or a moved shape met first.
@derive(Copy)
pub struct Hit {
    pub body: BodyId
    pub collider: ColliderId
    /// Where, in the world.
    pub point: math.Vec3
    /// Out of what was met, at length 1.
    pub normal: math.Vec3
    /// How far along the way, from 0 to 1.
    pub fraction: f32
    /// The same in metres.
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
    pub point: math.Vec3
    /// 0 inside.
    pub distance: f32
}

/// The first thing on the line between two points, without what the line starts inside of. For a line of
/// sight and for ground under a foot. For shots use `sweep`.
pub fn Space.ray(s: Space, from: math.Vec3, to: math.Vec3, filter: Filter = Filter {}) -> Option<Hit>

/// Everything on the line between two points, nearest first, each collider once where the line enters it.
/// Like `ray` it leaves out what the line starts inside of, and it is not for shots: use `sweep`.
pub fn Space.ray_all(s: Space, from: math.Vec3, to: math.Vec3, filter: Filter = Filter {}) -> Vec<Hit>

/// The first thing `shape` meets on its way from the pose `from` to the place `to`, without turning. The
/// shape stops a millimetre before it, so the place it stops at is free. A shape that touches something at
/// the start meets it at fraction 0, unless it moves away.
pub fn Space.cast(s: Space, shape: Shape, from: Pose, to: math.Vec3, filter: Filter = Filter {}) -> Option<Hit>

/// Something that a shot met on its way through a step.
@derive(Copy)
pub struct Strike {
    pub body: BodyId
    pub collider: ColliderId
    /// Where the surfaces met, in the world.
    pub point: math.Vec3
    /// Out of what was met, at length 1. Against the way of the shot when it began inside.
    pub normal: math.Vec3
    /// How far along the way, from 0 to 1. 0 when it began inside.
    pub fraction: f32
    /// The shot was already inside at the start of its way. A foe who touches the shooter is met so, and
    /// so is the shooter: leave them out with `Filter.except` or a mask.
    pub inside: bool
}

/// Everything that a shot meets on its way through one step, in the order in which it meets it. For
/// whatever flies: bullets, arrows, sparks.
///
/// Give the way of this step, from where the shot was to where it is going, and its radius, or 0 for a
/// ray. Do it once in every step, after `step`:
///
/// `for hit in space.sweep(from, from.add(velocity.scale(dt)), 0.05) { .. }`
///
/// Between the two places everything else moved too, and the sweep takes that into account. So a foe that
/// steps over a shot is hit wherever the steps fall, which a `ray` misses. How a target turned in the
/// step does not count, and the triangles of a level are open from behind.
pub fn Space.sweep(s: Space, from: math.Vec3, to: math.Vec3, radius: f32 = 0.0, filter: Filter = Filter {}) -> Vec<Strike>

/// `sweep` for a shape that keeps its rotation, such as a sword or a thrown crate.
pub fn Space.sweep_shape(s: Space, shape: Shape, from: Pose, to: math.Vec3, filter: Filter = Filter {}) -> Vec<Strike>

/// A body near a place.
@derive(Copy)
pub struct Near {
    pub body: BodyId
    /// From the place to the surface of the body. 0 inside.
    pub distance: f32
    /// Where the body's centre of mass is. A kinematic or fixed body has its own place for it.
    pub center: math.Vec3
    /// The body's own number, see `Space.set_tag`.
    pub tag: u64
}

/// Calls `f` for every body whose surface is within `reach` of `at`, in no useful order, though the same on
/// every run. It looks only at what is close by, so a crowd ten times as large costs no more when it is
/// not denser. A body with several colliders is met once for each that is near.
///
/// `space.near(at, 3.0, phys3.Filter { mask: FOES }) { n => heal(n.body) }`
pub fn Space.near(s: Space, at: math.Vec3, reach: f32, filter: Filter = Filter {}, f: (Near) -> ())

/// The nearest body within `reach` of `at` for which `ok` answers true. It looks near `at` first and stops
/// when nothing nearer can come, so it stays quick in a crowd and with a long reach. Of two at the same
/// distance the one with the lower place counts.
///
/// `space.nearest(at, 50.0, phys3.Filter { mask: FOES }) { b => !struck.contains(b) }`
pub fn Space.nearest(s: Space, at: math.Vec3, reach: f32, filter: Filter = Filter {}, ok: BodyId -> bool) -> Option<Near>

/// Every collider that overlaps `shape` at `at`.
pub fn Space.overlap(s: Space, shape: Shape, at: Pose, filter: Filter = Filter {}) -> Vec<Found>

/// Every collider that holds the point, for picking with a pointer.
pub fn Space.at_point(s: Space, p: math.Vec3, filter: Filter = Filter {}) -> Vec<Found>

/// Every collider whose box meets `bounds`. Quick, and only as exact as a box.
pub fn Space.in_box(s: Space, bounds: Bounds, filter: Filter = Filter {}) -> Vec<Found>

/// The surface nearest to `p`, when one is within `reach`.
pub fn Space.closest(s: Space, p: math.Vec3, reach: f32, filter: Filter = Filter {}) -> Option<Close>
```

## `shape.blood`: The shapes a body can have, and the store of hulls, meshes and height fields behind them

```blood
/// Names a hull in a `Space`.
@derive(Copy, Eq, Show, sack.Saved)
pub struct HullId {
    // private state
}

/// Names a triangle mesh in a `Space`.
@derive(Copy, Eq, Show, sack.Saved)
pub struct MeshId {
    // private state
}

/// Names a height field in a `Space`.
@derive(Copy, Eq, Show, sack.Saved)
pub struct FieldId {
    // private state
}

/// What a collider looks like, around its own origin.
@derive(Copy, Eq, sack.Saved)
pub enum Shape {
    Ball { radius: f32 }
    /// A rounded rod along `Y`. `half` is half the length between the centres of its two ends.
    Capsule { half: f32, radius: f32 }
    /// A box. `half` holds its half sizes.
    Cuboid { half: math.Vec3 }
    /// A convex solid made with `Space.add_hull`.
    Hull { id: HullId }
    /// A world of triangles made with `Space.add_mesh`. It has no mass, so its body does not move on
    /// its own. Its triangles are solid from their anticlockwise side.
    Mesh { id: MeshId }
    /// Ground made with `Space.add_field`. Like a mesh, it has no mass.
    Field { id: FieldId }
}

/// A ball.
pub fn Shape.ball(radius: f32) -> Shape

/// The whole size of a capsule, round ends included.
@derive(Copy, Eq)
pub struct CapsuleSize { pub height: f32, pub radius: f32 }

/// An upright capsule around the body's origin. A good character:
/// `Shape.capsule(height: 1.8, radius: 0.3)`.
pub fn Shape.capsule(size: CapsuleSize) -> Shape

/// A box with these sides in metres. One constant can be the body and the picture:
/// `phys3.Shape.box(DOOR)` beside `sack.Mesh { model: sack.BOX, stretch: DOOR }`.
pub fn Shape.box(size: math.Vec3) -> Shape
```

## `space.blood`: A space of rigid bodies: what is in it, and how a game adds, moves and removes it

```blood
/// Whether two colliders started to touch or stopped.
@derive(Copy, Eq, Show, sack.Saved)
pub enum Phase { Began, Ended }

/// Two colliders started or stopped touching. Take them with `Space.take_touches` after a step.
@derive(Copy)
pub struct Touch {
    pub phase: Phase
    pub a: BodyId
    pub b: BodyId
    pub collider_a: ColliderId
    pub collider_b: ColliderId
    /// One of the two is a sensor.
    pub sensor: bool
    /// Where, in the world. Zero for `Ended` and for a sensor.
    pub point: math.Vec3 = math.Vec3.ZERO
    /// From `a` to `b`. Zero for `Ended` and for a sensor.
    pub normal: math.Vec3 = math.Vec3.ZERO
    /// How fast they closed in, for the volume of a sound.
    pub speed: f32 = 0.0
}

/// The other body, when `id` is one of the two.
pub fn Touch.other(t: Touch, id: BodyId) -> Option<BodyId>

/// One body pushing on another right now.
@derive(Copy)
pub struct Push {
    pub other: BodyId
    pub point: math.Vec3
    /// Towards the body that was asked about.
    pub normal: math.Vec3
    /// What it gives in a step at the rate of the last substep, as mass times speed. For a body at rest that
    /// is its weight times the seconds of the step. 0 when the two only stand close. `Touch.speed` tells how
    /// hard a blow was.
    pub impulse: f32
}

/// Bodies, their colliders and joints, and all that the solver remembers about them.
pub struct Space {
    pub gravity: math.Vec3 = math.Vec3 { x: 0.0, y: -9.81, z: 0.0 }
    pub config: Config = Config {}
    // private state
}

/// An empty space with gravity of 9.81 downwards.
pub fn Space.new() -> Space

/// An empty space beside another one, such as a preview beside the level. Give each its own number, and
/// neither takes an id of the other, even when both were filled by the same calls.
pub fn Space.numbered(number: u8) -> Space

/// Adds a triangle mesh, to use as `Shape.Mesh { id }`.
pub fn Space.add_mesh(mut s: Space, move mesh: Mesh) -> MeshId

/// Makes triangles solid in one call, such as those of a loaded model or of ground that the game draws itself: the corners, and three
/// numbers of corners for each triangle, as `assets.Model.triangles` answers them. The shape is for a `Collider` on a body that is
/// `Body.fixed()`. `None` when no triangle has an area, and `problems()` says so. Its triangles are solid from their anticlockwise side.
pub fn Space.add_triangles(mut s: Space, points: [math.Vec3], corners: [u32]) -> Option<Shape>

/// Adds a height field, to use as `Shape.Field { id }`.
pub fn Space.add_field(mut s: Space, move field: Field) -> FieldId

/// Adds a body at `at`. Give it an outline with `attach`.
///
/// When a number in `body` or `at` is not one, nothing is added, the id names nobody, and `problems()` says
/// why.
pub fn Space.add(mut s: Space, body: Body, at: Pose) -> BodyId

/// Adds a body with one collider. The common case. When either is refused, no body is made.
pub fn Space.put(mut s: Space, body: Body, c: Collider, at: Pose) -> BodyId

/// Gives a body an outline. Its mass follows from all it carries.
///
/// A shape that encloses nothing, or a density, friction or bounce out of range, is refused. The body
/// then stays as it was, the id names nothing, and `problems()` says why.
pub fn Space.attach(mut s: Space, body: BodyId, c: Collider) -> ColliderId

/// Removes a body with its colliders and joints, and ends what it touches. Does nothing when it is already
/// gone. An id of another space is a mistake, see `problems()`.
pub fn Space.remove(mut s: Space, id: BodyId)

/// Takes one shape off its body. Does nothing when it is gone.
pub fn Space.detach(mut s: Space, id: ColliderId)

/// Whether `id` still names a body. A disabled one counts.
pub fn Space.has(s: Space, id: BodyId) -> bool

/// Whether `id` still names a collider.
pub fn Space.has_collider(s: Space, id: ColliderId) -> bool

/// The colliders of a body, the last attached first.
pub fn Space.colliders_of(s: Space, id: BodyId) -> Vec<ColliderId>

/// What a collider is made of now.
pub fn Space.collider(s: Space, id: ColliderId) -> Option<Collider>

/// Makes a collider into another one in place: a player who ducks, a door that turns to ice. A new kind of
/// shape, other layers, or turning a sensor into something solid ends its touches and begins them again.
pub fn Space.change_collider(mut s: Space, id: ColliderId, c: Collider)

/// Every body, in the order of their places. A new body can take the place of one that is gone.
pub fn Space.bodies(s: Space) -> Vec<BodyId>

/// How many bodies there are.
pub fn Space.len(s: Space) -> u64

/// How many dynamic bodies the next step works on.
pub fn Space.awake_len(s: Space) -> u64

/// Takes a body out of the space for a while, or brings it back: a level of a tower that is not on the
/// screen, a pickup that comes back. See `Body.enabled`.
pub fn Space.set_enabled(mut s: Space, id: BodyId, on: bool)

/// Whether a body is in the space and not disabled.
pub fn Space.enabled(s: Space, id: BodyId) -> bool

/// Makes a body into another one in place: its kind, its velocity and all else that `Body` says. It keeps
/// its id, its place, its colliders and its joints.
pub fn Space.change(mut s: Space, id: BodyId, body: Body)

/// Where a body is. Reads with an id that names nobody answer zero, here and below, and `explain(id)`
/// says why.
pub fn Space.pose(s: Space, id: BodyId) -> Pose

/// Where a body's centre of mass is. A kinematic or fixed body has its own place for it.
pub fn Space.center(s: Space, id: BodyId) -> math.Vec3

/// How fast a body's centre of mass moves, in its own time.
pub fn Space.velocity(s: Space, id: BodyId) -> math.Vec3

/// The axis a body turns around, as long as its speed in radians a second of its own time.
pub fn Space.spin(s: Space, id: BodyId) -> math.Vec3

/// How fast the point `at` in the world moves when it is fixed to the body.
pub fn Space.velocity_at(s: Space, id: BodyId, at: math.Vec3) -> math.Vec3

/// The mass of a dynamic body. 0 for the other kinds.
pub fn Space.mass(s: Space, id: BodyId) -> f32

/// Whether a body is asleep. It wakes when something touches it or changes it. A disabled body does not
/// count as asleep.
pub fn Space.asleep(s: Space, id: BodyId) -> bool

/// A number of the game's own on a body, such as an index below 2^32. 0 at first. In a world the module
/// keeps the entity here.
pub fn Space.tag(s: Space, id: BodyId) -> u64

/// Gives a body a number of the game's own.
pub fn Space.set_tag(mut s: Space, id: BodyId, tag: u64)

/// Sets how fast a body moves and wakes it. A fixed body stays where it is.
pub fn Space.set_velocity(mut s: Space, id: BodyId, v: math.Vec3)

/// Sets how fast a body turns and wakes it.
pub fn Space.set_spin(mut s: Space, id: BodyId, w: math.Vec3)

/// Puts a body somewhere else at once. It does not sweep the way between, so it can land inside
/// something, which then pushes it out. To move a lift, set its velocity or use `drive_to`: then it carries
/// what stands on it.
pub fn Space.teleport(mut s: Space, id: BodyId, to: Pose)

/// Moves a kinematic body so that it is at `to` after `seconds`, and carries what stands on it: a lift that
/// follows a path of the game's own. Call it before every step. A body with another kind gets the speed too.
pub fn Space.drive_to(mut s: Space, id: BodyId, to: Pose, seconds: f32)

/// Pushes on a body at its centre of mass during the next step, in newtons. Call it before every step for a
/// steady push.
pub fn Space.add_force(mut s: Space, id: BodyId, force: math.Vec3)

/// `add_force` at a point in the world, so that it turns the body too.
pub fn Space.add_force_at(mut s: Space, id: BodyId, force: math.Vec3, at: math.Vec3)

/// Turns a body during the next step, in newton metres.
pub fn Space.add_torque(mut s: Space, id: BodyId, torque: math.Vec3)

/// Changes a body's velocity at once by `impulse` over its mass: a jump, a blow. In newton seconds.
pub fn Space.kick(mut s: Space, id: BodyId, impulse: math.Vec3)

/// `kick` at a point in the world, so that it turns the body too.
pub fn Space.kick_at(mut s: Space, id: BodyId, impulse: math.Vec3, at: math.Vec3)

/// Lets time run slower or faster for one body. See `Body.time`.
pub fn Space.set_time(mut s: Space, id: BodyId, share: f32)

/// How fast time runs for a body. 0 when the id names nobody.
pub fn Space.time_of(s: Space, id: BodyId) -> f32

/// Wakes a body and all that it sleeps with.
pub fn Space.wake(mut s: Space, id: BodyId)

/// What pushes on a body now, also when it sleeps or stands still, or when the other one does. Both of them name the
/// same push.
pub fn Space.pushes(s: Space, id: BodyId) -> Vec<Push>

/// Whether something holds the body up: a push that points at most `steepest` radians away from `up`.
pub fn Space.stands(s: Space, id: BodyId, up: math.Vec3, steepest: f32) -> bool

/// The touches that began or ended since the last step began, oldest first, to look at. Several systems
/// can read them, and the next step replaces them.
pub fn Space.touches(s: Space) -> [Touch]

/// Takes the touches out, so that nobody handles one twice. The next step drops the ones nobody took.
pub fn Space.take_touches(mut s: Space) -> Vec<Touch>

/// How many pairs of colliders touch, sleeping ones too.
pub fn Space.touching_len(s: Space) -> u64

/// The deepest overlap of any two bodies as the last step found it, in metres. 0 when nothing overlaps.
/// A measure of how well the solver keeps up.
pub fn Space.deepest(s: Space) -> f32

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
    /// The memory that bodies, colliders and contacts need, in bytes, without meshes and hulls.
    pub bytes: u64
}

/// Counts what a space holds.
pub fn Space.counts(s: Space) -> Counts

/// A number that changes when any bit of the state of any body changes. Two runs are the same when
/// their digests are.
pub fn Space.digest(s: Space) -> u64
```

## `step.blood`: One step of a space, from the forces to the touches

```blood
/// Moves everything ahead by `dt` seconds. Call it with the same `dt` every time.
pub fn Space.step(mut s: Space, dt: f32)

/// `step` on every thread that `std.tasks.Tasks` gives. It ends in the same state as `step`, to the last
/// bit, whatever the number of threads.
///
/// It is for programs that drive a space themselves, such as a server: `provide { std.tasks.PoolTasks }`.
/// It pays off from about a thousand awake bodies.
pub fn Space.step_on_threads(mut s: Space, dt: f32) needs { std.tasks.Tasks }
```

## `terrain.blood`: Entity ground, cached in the physics part

```blood
/// Keeps every ground entity solid, including holes and edits, before `step`. Its Transform3 places the
/// first height at local X=0,Z=0 in drawing and collision alike. Scale must be positive and finite.
/// Changed chunks rebuild; unchanged chunks allocate nothing. Removing either component removes its ground.
/// The cache and its physics shapes save with Part; no extra field is needed in the game's world.
/// A paged source instead uses `stand_on_pages(mut land, transform)`, which pins fine data and bounds its local cache.
pub fn Part.stand_on<G: sack.HeightGround + std.Storable>(mut p: Part, ground: sack.Store<G>, transform: sack.Store<sack.Transform3>)
```

## `thickness.blood`: Length inside solid colliders, including a line whose endpoints are inside them

```blood
/// Metres of solid matter on the segment. Overlapping colliders count once and air gaps count zero.
/// Includes endpoints inside a ball, capsule, box or convex hull. Triangle meshes and height fields
/// describe surfaces, with no solid thickness. The usual layer, sensor and excluded-body filter applies.
/// A zero-length or non-finite segment returns zero.
pub fn Space.thickness(s: Space, from: math.Vec3, to: math.Vec3, filter: Filter = Filter {}) -> f32
```
