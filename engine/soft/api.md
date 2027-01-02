# API of `soft`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Cloth, ropes and soft bodies in 3D: flags, capes, rope bridges, jelly and tyres. The comment in [`package.blood`](package.blood) says how to begin. These are the 26 types and 78
functions of the package, in the namespace `soft`.

| File | What it holds |
|---|---|
| `part` | Soft things as a module of a game |
| `linear` | Vectors, one at a time and eight side by side |
| `make` | Descriptions of things to make, in numbers that a person can measure at a table |
| `piece` | A piece: one rope, one cloth or one soft body, as plain data |
| `self` | A cloth against itself |
| `shapes` | The shapes that a piece can touch |
| `space` | A space holds pieces and the solids they touch, and steps them together |
| `step` | A step: small steps for all pieces and solids together, so that a load on a rope is felt at once |
| `tear` | Tearing |

## `part.blood`: Soft things as a module of a game

```blood
/// What pieces touch, on an entity with a `sack.Transform3`. It goes where the transform goes.
@derive(sack.Component)
pub struct Obstacle {
    pub shape: Shape = Shape.Nothing
    pub friction: f32 = 0.5
    /// Kilograms, for a body in the game's own physics that pieces can push. Then `velocity` and `spin` must
    /// be those of the body, and the body must get what is in `Part.kicks` before its physics steps.
    pub mass: f32 = 0.0
    pub velocity: math.Vec3 = math.Vec3.ZERO
    pub spin: math.Vec3 = math.Vec3.ZERO
}

/// One grip on a piece.
@derive(sack.Saved)
pub struct Pin {
    pub which: Where
    /// The entity it is tied to, which needs a `soft.Obstacle`. `None` is the place where it is now.
    pub to: Option<sack.Id> = Option.None
}

/// Where a piece is held. A game that lets go takes a pin out of the list or the component off the entity.
@derive(sack.Component)
pub struct Pins { pub list: Vec<Pin> = [] }

/// An impulse that pieces gave an entity in the last step, for `kick_at` of its body.
@derive(Copy, sack.Saved)
pub struct EntityKick { pub entity: sack.Id, pub impulse: math.Vec3, pub at: math.Vec3 }

/// Which entity has which piece and which solid.
@derive(sack.Saved)
pub struct Owners {
    // private state
}

/// Everything this module stores: `pub soft: soft.Part = soft.Part {}`.
@derive(sack.Part)
pub struct Part {
    pub sheet: sack.Store<Sheet> = sack.Store.new()
    pub rope: sack.Store<Rope> = sack.Store.new()
    pub block: sack.Store<Block> = sack.Store.new()
    pub tyre: sack.Store<Tyre> = sack.Store.new()
    pub obstacle: sack.Store<Obstacle> = sack.Store.new()
    pub pins: sack.Store<Pins> = sack.Store.new()
    /// Gravity, wind, and every call on pieces.
    pub space: Space = Space {}
    pub owners: Owners = Owners {}
    pub kicks: Kicks = Kicks {}
    /// Whether the pieces moved in the last step, for the pictures after it.
    pub stepped: sack.Stepped = sack.Stepped.new()
}

/// What the entities with a mass felt in the last step, and the others. The next step replaces it.
@derive(sack.Saved)
pub struct Kicks { pub list: Vec<EntityKick> = [] }

/// The piece of an entity in `Part.space`. It exists after the first step that saw the entity.
pub fn Part.piece_of(p: Part, e: sack.Id) -> Option<PieceId>

/// The entity that a piece in `Part.space` belongs to.
pub fn Part.entity_of(p: Part, piece: PieceId) -> Option<sack.Id>

/// What the module refused so far, one line each: the problems of the space, and entities that lack a
/// component they need. Empty in a game without mistakes.
pub fn Part.problems(p: Part) -> Vec<str>

/// Forgets the problems of the module and of its space.
pub fn Part.clear_problems(mut p: Part)
pub fn Owners.piece_of(o: Owners, e: sack.Id) -> Option<PieceId>

/// Where every point of an entity's piece is, for drawing. Empty before its first step.
pub fn Part.points(p: Part, e: sack.Id) -> Vec<math.Vec3>

/// Runs this module's system. A game calls it once from `fixed_update`. With bodies of its own physics it
/// calls it before that physics, and gives the bodies what is in `Part.kicks` in between.
pub fn step(mut p: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx)

/// `step` with seconds of the game's own: half of `cx.time.dt` for slow motion, 0 to hold the picture.
pub fn step_for(mut p: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx, seconds: f32)

/// Makes what is new, moves everything on by a step, and takes out what is gone.
pub fn simulate(
    mut space: Space, mut owners: Owners, mut kicks: Kicks, sheet: sack.Store<Sheet>, rope: sack.Store<Rope>, block: sack.Store<Block>, tyre: sack.Store<Tyre>
    obstacle: sack.Store<Obstacle>, pins: sack.Store<Pins>, transform: sack.Store<sack.Transform3>, seconds: f32,
)
```

## `linear.blood`: Vectors, one at a time and eight side by side

```blood
/// Where something is and how it is turned.
@derive(Copy, Eq, sack.Saved)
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
```

## `make.blood`: Descriptions of things to make, in numbers that a person can measure at a table

```blood
/// A woven cloth: a flag, a cape, a curtain, a net. Its top edge lies along +X with its middle at the pose
/// it is made at. It hangs down along -Y and faces +Z.
@derive(Copy, sack.Component)
pub struct Sheet {
    /// Metres.
    pub width: f32 = 1.0
    pub height: f32 = 1.0
    /// How wide it is at the bottom. 0 is as wide as at the top. A cape is wider.
    pub hem: f32 = 0.0
    /// Squares from left to right. More fold finer and cost more. The rows follow, so that squares are square.
    pub across: u32 = 24
    /// Kilograms for a square metre. Silk 0.05, cotton 0.15, denim 0.4, leather 0.9.
    pub weight: f32 = 0.15
    /// The pull in newtons that would make a strip one metre wide twice as long. Cotton 5000, a jumper 300.
    pub stretch: f32 = 5000.0
    /// How hard it is to pull a square of it into a diamond, in newtons a metre. Cloth gives easily here:
    /// silk 15, cotton 40, denim 150.
    pub shear: f32 = 40.0
    /// How far a strip sticks out over the edge of a table before its end hangs at 41.5 degrees, in metres.
    /// Silk 0.03, cotton 0.05, denim 0.09, leather 0.15.
    pub bend: f32 = 0.05
    /// Metres. Things keep half of it from its middle, and two layers all of it.
    pub thickness: f32 = 0.01
    pub friction: f32 = 0.4
    /// The share by which a side may grow longer before it tears, such as 0.3. 0 never tears.
    pub tears: f32 = 0.0
    /// It does not go through itself, for what lies in folds or wraps around something. It costs about as much
    /// again while it hangs, and several times as much in a heap.
    pub against_self: bool = false
    /// How much of the wind it catches. A net catches 0.1.
    pub air: f32 = 1.0
}

pub fn Sheet.silk(width: f32, height: f32) -> Sheet
pub fn Sheet.cotton(width: f32, height: f32) -> Sheet
pub fn Sheet.leather(width: f32, height: f32) -> Sheet

/// A rope, a chain or a cable between two places. It starts as it would hang.
@derive(Copy, sack.Component)
pub struct Rope {
    pub from: math.Vec3
    pub to: math.Vec3
    /// Metres. 0 is the straight way between the two ends.
    pub length: f32 = 0.0
    pub links: u32 = 24
    /// Kilograms for a metre. A clothes line 0.02, a climbing rope 0.07, a ship's rope 1.5.
    pub weight: f32 = 0.07
    /// The pull in newtons that would make it twice as long. A climbing rope 30000, steel cable 1000000.
    pub stretch: f32 = 30000.0
    /// How far it sticks out over the edge of a table before its end hangs at 41.5 degrees, in metres.
    pub bend: f32 = 0.05
    /// Metres across.
    pub thickness: f32 = 0.02
    pub friction: f32 = 0.5
    /// The share by which a link may grow longer before it breaks. 0 never breaks.
    pub tears: f32 = 0.0
    pub air: f32 = 1.0
}

/// A soft solid in the shape of a box: jelly, rubber, a mattress. Its middle is at the pose it is made at.
@derive(Copy, sack.Component)
pub struct Block {
    /// Its sides in metres.
    pub size: math.Vec3 = math.Vec3 { x: 1.0, y: 1.0, z: 1.0 }
    /// Cells along its longest side.
    pub cells: u32 = 6
    /// Kilograms for a cubic metre. Water and jelly 1000, foam 50.
    pub density: f32 = 1000.0
    /// The pressure in pascals that would press it to nothing if it kept giving way as at first. Jelly
    /// 10000, a gummy bear 100000, a car tyre 3000000.
    pub stiffness: f32 = 50000.0
    /// How much of a squeeze comes out at the sides: 0 like cork, 0.5 like water. At most 0.49.
    pub squash: f32 = 0.45
    pub friction: f32 = 0.6
}

/// A skin of triangles: clothes, a bag, and with `pressure` a balloon or a tyre.
@derive(Copy, sack.Dump)
pub struct Shell {
    /// Kilograms for a square metre.
    pub weight: f32 = 0.3
    /// The pull in newtons that would make a strip one metre wide twice as long.
    pub stretch: f32 = 5000.0
    /// How far a strip sticks out over the edge of a table before its end hangs at 41.5 degrees, in metres.
    pub bend: f32 = 0.05
    pub thickness: f32 = 0.01
    pub friction: f32 = 0.5
    /// The pressure in pascals inside a closed shell, over that outside. A party balloon 3000, a football
    /// 60000. It rises when the shell is pressed together.
    pub pressure: f32 = 0.0
    pub tears: f32 = 0.0
    /// It does not go through itself.
    pub against_self: bool = false
    pub air: f32 = 1.0
}

/// A tyre that stands upright, with its axle along Z and its middle at the pose it is made at.
@derive(Copy, sack.Component)
pub struct Tyre {
    /// From the axle to the outside, in metres.
    pub radius: f32 = 0.35
    /// How thick the tube is.
    pub tube: f32 = 0.2
    pub around: u32 = 32
    pub across: u32 = 12
    pub skin: Shell = Shell { weight: 10.0, stretch: 60000.0, bend: 0.1, pressure: 20000.0, friction: 0.9 }
}

pub fn Piece.sheet(s: Sheet, at: Pose = Pose {}) -> Piece
pub fn Piece.rope(r: Rope) -> Piece
pub fn Piece.block(b: Block, at: Pose = Pose {}) -> Piece

/// A skin from the points and triangles of a model. Triangles are anticlockwise when seen from
/// outside.
pub fn Piece.shell(points: [math.Vec3], triangles: [(u32, u32, u32)], s: Shell = Shell {}, at: Pose = Pose {}) -> Piece
pub fn Piece.tyre(t: Tyre, at: Pose = Pose {}) -> Piece
```

## `piece.blood`: A piece: one rope, one cloth or one soft body, as plain data

```blood
/// One rope, cloth or soft body. A `Space` holds them, and a tool can also step one by itself.
pub struct Piece {
    // private state
}

/// How many points a piece has.
pub fn Piece.len(p: Piece) -> u64

/// Where a point is. In `update`, `late_update` and `draw` a piece of a `soft.Part` is where the picture shows it, as
/// transforms are. What a call on the space does, such as `Space.hold_to`, goes by where the point truly is, in every hook.
pub fn Piece.point(p: Piece, i: u64) -> math.Vec3

/// Where every point is: see `Piece.point`.
pub fn Piece.points(p: Piece) -> Vec<math.Vec3>

/// The triangles of the outside, as places in `points`, anticlockwise when seen from outside. They change
/// only when something tears.
pub fn Piece.faces(p: Piece) -> Vec<(u32, u32, u32)>

/// How fast a point moves, in metres a second.
pub fn Piece.velocity(p: Piece, i: u64) -> math.Vec3

/// The mass of the whole piece in kilograms.
pub fn Piece.mass(p: Piece) -> f32

/// A direction out of the surface at every point, for light. It leans to the larger triangles.
pub fn Piece.normals(p: Piece) -> Vec<math.Vec3>

/// The volume inside the outside, in cubic metres. 0 for a rope or an open sheet.
pub fn Piece.inside(p: Piece) -> f32

/// How much longer the most stretched link or side is than at rest, as a share. 0.05 is five in a hundred.
pub fn Piece.strain(p: Piece) -> f32

/// The energy of motion in joules.
pub fn Piece.motion(p: Piece) -> f32

/// The energy in joules that a rope or a cloth holds because it is stretched, sheared or bent along its
/// threads.
pub fn Piece.tension(p: Piece) -> f32
```

## `self.blood`: A cloth against itself

```blood
/// How many sides of triangles go through another triangle of the same piece. 0 in a cloth that never went
/// through itself. It looks at every pair, so it is for tests and tools.
pub fn Piece.tangles(p: Piece) -> u64
```

## `shapes.blood`: The shapes that a piece can touch

```blood
/// What a solid looks like to a piece, in the solid's own frame.
@derive(sack.Saved)
pub enum Shape {
    /// Nothing to touch. A handle that points are tied to.
    Nothing
    /// Everything below its own XZ plane is solid.
    Ground
    Ball { radius: f32 }
    /// Along its own Y. `half` is half the length of the straight part.
    Capsule { half: f32, radius: f32 }
    Cuboid { half: math.Vec3 }
    Hull(Hull)
    Mesh(Mesh)
    Field(Field)
}

pub fn Shape.ball(radius: f32) -> Shape

/// The whole size of a capsule, round ends included.
@derive(Copy, Eq)
pub struct CapsuleSize { pub height: f32, pub radius: f32 }

/// An upright capsule around the solid's place: `Shape.capsule(height: 1.8, radius: 0.3)`.
pub fn Shape.capsule(size: CapsuleSize) -> Shape

/// A box with these full sizes.
pub fn Shape.box(size: math.Vec3) -> Shape

/// The convex hull of a few points. `None` when they lie in one plane.
pub fn Shape.hull(points: [math.Vec3]) -> Option<Shape>

/// The triangles of a level, as `Mesh.from_triangles` takes them.
pub fn Shape.mesh(points: [math.Vec3], triangles: [(u32, u32, u32)]) -> Option<Shape>

/// Ground from heights, as `Field.from_heights` takes them.
pub fn Shape.field(heights: [f32], across: u64, cell: f32) -> Option<Shape>

/// The planes around a convex body. A place inside is behind all of them.
@derive(sack.Saved)
pub struct Hull {
    // private state
}

/// Every plane through three points that has no point in front of it. For the few points of a crate, a
/// rock or a ramp. Time grows with the fourth power of their number.
pub fn Hull.around(points: [math.Vec3]) -> Option<Hull>

/// The triangles of a level, sorted into cubes so that the near ones are found at once.
@derive(sack.Saved)
pub struct Mesh {
    // private state
}

/// Builds a mesh. Its triangles are solid from their anticlockwise side. `None` when a triangle names a point
/// that is not there, or none has an area.
pub fn Mesh.from_triangles(points: [math.Vec3], triangles: [(u32, u32, u32)]) -> Option<Mesh>

/// Ground from heights.
@derive(sack.Saved)
pub struct Field {
    // private state
}

/// Builds ground: `across` heights along `X` for each of the rows along `Z`, `cell` apart, with its middle at
/// the solid's place. `None` when the grid has fewer than two points a side or the heights do not fill it.
pub fn Field.from_heights(heights: [f32], across: u64, cell: f32) -> Option<Field>

/// How far a place in the shape's own frame is from its surface, below 0 inside, and which way is out.
/// A place beside a mesh or a field is far.
pub fn Shape.gap(s: Shape, p: math.Vec3) -> (f32, math.Vec3)
```

## `space.blood`: A space holds pieces and the solids they touch, and steps them together

```blood
/// Names a piece in a space. It goes stale when the piece is removed, and never names a later one.
@derive(Copy, Eq, Show, sack.Saved)
pub struct PieceId {
    // private state
}

/// Names a solid in a space.
@derive(Copy, Eq, Show, sack.Saved)
pub struct SolidId {
    // private state
}

/// Something hard that pieces touch or hang from: a wall, a player's capsule, the hand of a character.
/// `soft` does not move solids. The game says where each one goes, and passes on the kicks that pieces gave it.
@derive(sack.Saved)
pub struct Solid {
    pub shape: Shape = Shape.Nothing
    /// Kilograms, for a body in the game's own physics that pieces can push. Such a solid needs
    /// `Space.follow_body` before each step. 0 is a wall, a hand or a lift that nothing pushes.
    pub mass: f32 = 0.0
    pub friction: f32 = 0.5
    /// A number for the game, such as the body in the game's own physics. It comes back in `Kick`.
    pub tag: u64 = 0
}

/// An impulse that the pieces gave a solid in the last step, at a place in the world: what `kick_at` of `phys3`
/// takes.
@derive(Copy, sack.Saved)
pub struct Kick {
    pub solid: SolidId
    /// The solid's `tag`.
    pub tag: u64
    /// Newton seconds.
    pub impulse: math.Vec3
    /// For a body, seen from where `follow_body` put it.
    pub at: math.Vec3
}

/// How the solver works.
@derive(Copy, Eq, sack.Saved)
pub struct Config {
    /// How many short steps make up one step. More is stiffer, calmer and slower.
    pub substeps: u32 = 10
}

/// Which points of a piece to hold.
@derive(sack.Saved)
pub enum Where {
    All
    /// The top row of a sheet. The highest points of anything else. The others likewise.
    Top
    Bottom
    Left
    Right
    /// The two upper corners of a sheet.
    TopCorners
    /// All four corners of a sheet.
    Corners
    /// The first and the last point of a rope.
    Start
    End
    /// Every point within `reach` metres of a place in the world. It goes by where the points truly are, and `update` sees them up to a
    /// step behind. So look for them in `fixed_update`, or name them with `Points`.
    Near { at: math.Vec3, reach: f32 }
    /// By number, as in `Space.points`.
    Points(Vec<u32>)
}

/// Pieces, solids, and the air around them.
@derive(sack.Saved)
pub struct Space {
    pub gravity: math.Vec3 = math.Vec3 { x: 0.0, y: -9.81, z: 0.0 }
    /// Metres a second.
    pub wind: math.Vec3 = math.Vec3.ZERO
    /// How much the wind changes from place to place and from moment to moment, as a share of it. A flag
    /// needs some to wave.
    pub gusts: f32 = 0.3
    pub config: Config = Config {}
    // private state
}

pub fn Space.new() -> Space

/// An empty space beside another one, such as a preview beside the level. Give each its own number, 1 to
/// 255, and neither takes an id of the other, even when both hold the same things.
pub fn Space.numbered(number: u8) -> Space

/// How many pieces there are.
pub fn Space.len(s: Space) -> u64

/// Adds a piece that was made with `Piece.sheet`, `Piece.rope`, `Piece.block`, `Piece.shell` or `Piece.tyre`.
pub fn Space.add(mut s: Space, move piece: Piece) -> PieceId
pub fn Space.sheet(mut s: Space, what: Sheet, at: Pose = Pose {}) -> PieceId
pub fn Space.rope(mut s: Space, what: Rope) -> PieceId
pub fn Space.block(mut s: Space, what: Block, at: Pose = Pose {}) -> PieceId
pub fn Space.tyre(mut s: Space, what: Tyre, at: Pose = Pose {}) -> PieceId
pub fn Space.has(s: Space, id: PieceId) -> bool

/// How a message names a piece: `p3v1`, the place and how often it was used.
pub fn PieceId.label(id: PieceId) -> str

/// How a message names a solid: `s3v1`.
pub fn SolidId.label(id: SolidId) -> str

/// Why `id` names no piece of this space, and "" when it names one. A read with such an id answers nothing,
/// so this is how to find out.
pub fn Space.explain(s: Space, id: PieceId) -> str

/// The same for a solid.
pub fn Space.explain_solid(s: Space, id: SolidId) -> str

/// Takes a piece out.
pub fn Space.remove(mut s: Space, id: PieceId)

/// The piece itself, for its points, faces, normals, strain and volume.
pub fn Space.piece(s: Space, id: PieceId) -> Option<Piece>

/// Where every point of a piece is. Empty when the piece is gone.
pub fn Space.points(s: Space, id: PieceId) -> Vec<math.Vec3>

/// Where one point of a piece is.
pub fn Space.point(s: Space, id: PieceId, i: u64) -> math.Vec3

/// Adds something hard at `at`.
pub fn Space.solid(mut s: Space, what: Solid, at: Pose = Pose {}) -> SolidId
pub fn Space.has_solid(s: Space, id: SolidId) -> bool

/// Moves a solid so that it is at `to` after `seconds`, and carries along what lies on it: a lift, a hand, a
/// player. Call it before every step for what the game moves by itself. Once there, it stays.
pub fn Space.drive_to(mut s: Space, id: SolidId, to: Pose, seconds: f32)

/// Says where a body of the game's own physics is now and how fast it goes. The next step moves it on from
/// there, and what the pieces do to it comes back from `kicks`. Call it before `step`, and let the physics
/// step after it. Then nobody hears of a pull too late.
pub fn Space.follow_body(mut s: Space, id: SolidId, at: Pose, velocity: math.Vec3, spin: math.Vec3 = math.Vec3.ZERO)

/// Puts a solid somewhere else at once. It does not sweep the way between. To move a lift, use `drive_to`:
/// then it carries what lies on it.
pub fn Space.teleport(mut s: Space, id: SolidId, to: Pose)

/// Takes a solid out. Points that it held go free.
pub fn Space.remove_solid(mut s: Space, id: SolidId)

/// What the pieces gave the solids in the last step: up to three kicks for each solid that felt something.
/// Give them to the bodies before those step:
/// `for k in s.kicks() { bodies.kick_at(body(k.tag), k.impulse, k.at) }`.
pub fn Space.kicks(s: Space) -> [Kick]

/// How many places tore in the last step, for a sound or for sparks.
pub fn Space.tore(s: Space) -> u64

/// Ties points of a piece to a place in the world, where they are now. Answers how many points it holds.
pub fn Space.hold(mut s: Space, id: PieceId, which: Where) -> u64

/// Ties points of a piece to a solid, at the places where they are now. They go where it goes.
pub fn Space.hold_to(mut s: Space, id: PieceId, which: Where, solid: SolidId) -> u64

/// Lets go of points that were held. Answers how many.
pub fn Space.let_go(mut s: Space, id: PieceId, which: Where) -> u64

/// The numbers of the points that a `Where` means.
pub fn Piece.find(p: Piece, which: Where) -> Vec<u32>

/// What the space refused so far, one line each, oldest first and at most 32. Empty in a game without
/// mistakes.
pub fn Space.problems(s: Space) -> Vec<str>

/// Forgets them, for a tool that has shown them.
pub fn Space.clear_problems(mut s: Space)

/// A number that changes when any bit of any piece changes. Two runs are the same when their digests are.
pub fn Space.digest(s: Space) -> u64
```

## `step.blood`: A step: small steps for all pieces and solids together, so that a load on a rope is felt at once

```blood
/// Moves everything on by `dt` seconds.
pub fn Space.step(mut s: Space, dt: f32)
```

## `tear.blood`: Tearing

```blood
/// How many separate parts the piece has. 1 until a tear goes all the way through.
pub fn Piece.parts(p: Piece) -> u64
```
