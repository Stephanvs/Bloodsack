# API of `rays`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

One scene for all rays. The comment in [`package.blood`](package.blood) says how to begin. These are the 25 types and 47
functions of the package, in the namespace `rays`.

| File | What it holds |
|---|---|
| `room` | The scene on the GPU: three buffers and two arrays of pictures |
| `scene` | What stands where, for rays |
| `shaders` | `shaders` |
| `shape` | Shapes that rays can meet, and how they become shells: triangles in the order of a tree, and the tree |
| `tiles` | Casting rays over a picture in pieces, so that no piece can hold the graphics card for long, whatever the scene |
| `tracing` | The layer that keeps the scene for rays, and the service that hands it out |
| `tree` | Trees of boxes, so that a ray meets a few triangles instead of all |
| `walk` | The walk of `rays.slangh` on the CPU, step for step, over the same words |

## `room.blood`: The scene on the GPU: three buffers and two arrays of pictures

```blood
/// What a shader with `rays.slangh` reads. Bind `colors` and `numbers` side by side, and `scene`, `corners` and `facts`.
@derive(Copy)
pub struct Room {
    /// The trees, or what the hardware has in their place.
    pub scene: gpu.Buffer
    pub corners: gpu.Buffer
    pub facts: gpu.Buffer
    /// Colour and glow of every material, one layer each.
    pub colors: gpu.Sampled
    /// Roughness, metallic and normals.
    pub numbers: gpu.Sampled
    /// Counts rays that gave up. A pass that defines `RAYS_LOST` binds it among what it writes.
    pub lost: gpu.Buffer
}
```

## `scene.blood`: What stands where, for rays

```blood
/// Things that rays can meet. A scene with more keeps the ones that look largest.
pub const MOST_THINGS: u64 = 8192

/// Surfaces of all models together.
pub const MOST_SURFACES: u64 = 8192

/// Rows in `facts`, which `rays.slangh` repeats: four for the scene, then the things, the surfaces, and the dress of the
/// triangles.
pub const HEAD_ROWS: u64 = 4
pub const THING_ROWS: u64 = 12
pub const SURFACE_ROWS: u64 = 8
pub const THINGS_AT: u64 = 4
pub const SURFACES_AT: u64 = 98308
pub const DRESS_AT: u64 = 163844

/// Nodes at the start of the buffer for the tree of things.
pub const TOP_NODES: u64 = 16386

/// One thing in the scene.
@derive(Copy)
pub struct Placed {
    /// What `Scene.add` gave.
    pub shape: u64
    /// The top three rows of the matrix from the shape to the world. It may turn, move, scale, stretch and mirror. One that
    /// makes the shape flat gets a thickness that nobody sees, half a millimetre at most. One that leaves a line or a point has
    /// nothing that a ray could meet.
    pub rows: [f32; 12]
    /// The same one frame ago. A thing that is new stands still.
    pub last: Option<[f32; 12]> = .None
    /// Multiplies the colour of its surfaces.
    pub tint: [f32; 4] = [1.0; 4]
    /// The same number each frame for the same thing, or 0.
    pub key: u64 = 0
    /// One-based renderer instance for selective lamp-body shadows. Other scenes leave it 0.
    pub source: u32 = 0
}

/// How much work a frame may do.
@derive(Copy)
pub struct Budget {
    /// Boxes to look at while trees are built. 60,000 take about 1.6 milliseconds on a Ryzen 9 5950X.
    pub build: u64 = 60000
    /// Triangles of bent things that get their new pose. The first one always does, however large it is. With 0 none does, and
    /// rays meet them in their rest pose.
    pub bend: u64 = 400000
}

pub struct Scene {
    pub budget: Budget = Budget {}
    pub surfaces: u64 = 0



    /// What the GPU has to get, in order.
    pub sending: Vec<Sending> = []
    /// What the card has to build, in order, after it has `sending` and the corners of bent things.
    pub jobs: Vec<Job> = []
    // private state
}

/// A shape for a card that casts rays itself: triangles `first..first + solid` stop every ray, and the `asks` after them
/// must be asked. `first` names it, because no two that live share a triangle.
@derive(Copy, Eq, Show)
pub struct Body { pub first: u32, pub solid: u32, pub asks: u32 }

/// Work for such a card.
@derive(Copy, Eq, Show)
pub enum Job {
    /// Builds a body whose corners are in the buffer now. It never moves, so it can be made small afterwards.
    Build { body: Body }
    /// The corners of a body moved in this frame. When it is `new` it has to be built, and later it can be updated.
    Bend { body: Body, new: bool }
    /// A body is gone. Its triangles may belong to another one from the next job on.
    Drop { body: Body }
}

/// A thing in the scene of such a card. Its number for shaders is `place`.
@derive(Copy)
pub struct Instance {
    pub place: u32
    pub body: Body
    /// The top three rows of the matrix to the world.
    pub rows: [f32; 12]
    /// `MEETS_SOLID` and `MEETS_GLASS`.
    pub mask: u32
}

/// Everything that rays can meet now, for the card's own structure over all things.
pub fn Scene.instances(s: Scene) -> Vec<Instance>

/// Who will answer rays: trees in compute shaders, a card that needs `Scene.jobs`, or both to compare them.
@derive(Copy)
pub struct Ways { pub trees: bool = true, pub jobs: bool = false }

/// A scene with nothing in it. Surface 0 is white chalk. For a card that casts rays itself, leave out the `trees`
/// and ask for `jobs`: `Scene.new(budget, trees: false, jobs: true)`. To compare both ways, ask for both.
pub fn Scene.new(budget: Budget = Budget {}, ways: Ways = Ways {}) -> Scene

/// What was wrong with calls so far, oldest first.
pub fn Scene.problems(s: Scene) -> Vec<str>
pub fn Scene.clear_problems(mut s: Scene)

/// How many things rays can meet.
pub fn Scene.count(s: Scene) -> u64

/// Triangles that rays can meet, each shape counted once.
pub fn Scene.triangles(s: Scene) -> u64

/// Shapes that are not whole yet.
pub fn Scene.waiting(s: Scene) -> u64

/// Whether rays can meet a shape yet.
pub fn Scene.is_ready(s: Scene, shape: u64) -> bool

/// Adds a surface and gives its number.
pub fn Scene.add_surface(mut s: Scene, x: Surface) -> u32

/// Adds a shape and gives its number. Rays meet it once `work` has built its tree.
pub fn Scene.add(mut s: Scene, move x: Shape) -> u64

/// Takes a shape out. Things that show it are gone from the next `place` on.
pub fn Scene.remove(mut s: Scene, shape: u64)

/// Works on trees, as much as `budget.build` allows: first on the one of all things, then on shapes in the order they
/// came.
pub fn Scene.work(mut s: Scene)

/// Finishes everything now, for a first picture that must not wait.
pub fn Scene.work_all(mut s: Scene)

/// Says what is in the scene now, in the place of what was. Things of shapes that are not whole yet are left out until
/// they are. `eye` decides which ones count when there are too many.
pub fn Scene.place(mut s: Scene, list: [Placed], eye: math.Vec3 = math.Vec3.ZERO)
```

## `shaders.blood`: `shaders`

```blood
/// `bend_cs` of `shaders/bend.slang`.
pub fn bend_cs() -> gpu.Shader

/// `dress_cs` of `shaders/dress.slang`.
pub fn dress_cs() -> gpu.Shader

/// `picture_fs` of `shaders/picture.slang`.
pub fn picture_fs() -> gpu.Shader

/// `refit_cs` of `shaders/refit.slang`.
pub fn refit_cs() -> gpu.Shader

/// `shape_bend_cs` of `shaders/shape_bend.slang`.
pub fn shape_bend_cs() -> gpu.Shader
```

## `shape.blood`: Shapes that rays can meet, and how they become shells: triangles in the order of a tree, and the tree

```blood
/// A model as triangles. The renderer's models come by themselves. This is for everything else that draws.
pub struct Shape {
    /// Three for each triangle.
    pub corners: Vec<math.Vec3>
    /// One for each corner, or none. Without normals each triangle is flat.
    pub normals: Vec<math.Vec3> = []
    pub uvs: Vec<math.Vec2> = []
    /// Runs of triangles with one surface. Without any, all have surface 0, which is white chalk.
    pub parts: Vec<ShapePart> = []
    /// How far the triangles may be from what is drawn, in the shape's own units. Rays leave surfaces by that much.
    pub slack: f32 = 0.0
}

/// A run of triangles with one surface.
@derive(Copy)
pub struct ShapePart {
    /// The first triangle, and how many.
    pub first: u64
    pub count: u64
    /// What `Rays.add_surface` gave.
    pub surface: u32 = 0
    pub cover: Cover = Cover.Solid
}

/// What a ray does at a surface.
@derive(Copy, Eq, Show)
pub enum Cover {
    /// It stops.
    Solid
    /// It stops where the picture is solid.
    Cut
    /// It stops only when it asks for glass.
    Glass
}

/// The highest bit of a triangle's second word: no joint moves it.
pub const RIGID: u32 = 0x8000_0000

/// How a surface reflects light, as in `render.Material`, without pictures.
@derive(Copy)
pub struct Surface {
    /// Linear, with alpha.
    pub color: [f32; 4] = [1.0; 4]
    pub metallic: f32 = 0.0
    pub roughness: f32 = 1.0
    /// Light that it gives off, as `render.Material.glow`: 1 is as bright as white paper in the same picture.
    pub glow: math.Vec3 = math.Vec3.ZERO
    pub cover: Cover = Cover.Solid
}

/// Kinds of things that a ray can ask for: `Ray.meets` in `rays.slangh`.
pub const MEETS_SOLID: u32 = 1
pub const MEETS_GLASS: u32 = 2

/// Says what is wrong with a shape before a ray meets it.
pub fn Shape.problem(s: Shape) -> Option<str>

/// Three rows a triangle in `corners`, and four in `facts`.
pub const CORNER_ROWS: u64 = 3
pub const DRESS_ROWS: u64 = 4

/// A buffer of the scene. A row has 16 bytes.
@derive(Copy, Eq, Show)
pub enum Part { Nodes, Corners, Facts }

/// Words for a buffer of the scene, from a row on.
pub struct Sending { pub to: Part, pub row: u64, pub words: Vec<u32> }
```

## `tiles.blood`: Casting rays over a picture in pieces, so that no piece can hold the graphics card for long, whatever the scene

```blood
/// The most steps that all rays of one dispatch may do together. An RTX 3090 does them in about 2 milliseconds, and nothing
/// else on the computer can use the card until a dispatch is done.
pub const DISPATCH_STEPS: u64 = 1 << 28

/// A piece of a picture, for one dispatch.
@derive(Copy, Eq, Show)
pub struct Tile {
    pub x: u32
    pub y: u32
    pub width: u32
    pub height: u32
    /// The most that one of its rays may do: `Ray.steps` in the shader.
    pub steps: u32
}

/// Cuts a picture into pieces that each cost at most `DISPATCH_STEPS`, also when every ray gets lost. `rays` is how many
/// rays a pixel casts at most, and `steps` how many steps each may do. When even the smallest piece would cost too much,
/// its rays get fewer steps: a bad scene then costs quality and never the card.
///
/// ```
/// for t in rays.tiles(f.view.width, f.view.height) {
/// c.compute_uniform(1, t.words())          // `uint4` for `rays_pixel` in `rays.slangh`
/// let (x, y) = t.groups(8)                 // for `[numthreads(8, 8, 1)]`
/// p.dispatch(x, y)
/// }
/// ```
pub fn tiles(width: u32, height: u32, rays: u32 = 1, steps: u32 = 1024) -> Vec<Tile>

/// Four words for the shader: `rays_pixel` and `rays_steps` read them.
pub fn Tile.words(t: Tile) -> [u32; 4]

/// Workgroups of `side` by `side` pixels that cover the piece.
pub fn Tile.groups(t: Tile, side: u32) -> (u32, u32) requires side > 0

/// The most steps that a piece can cost with that many rays for each pixel.
pub fn Tile.cost(t: Tile, rays: u32 = 1) -> u64
```

## `tracing.blood`: The layer that keeps the scene for rays, and the service that hands it out

```blood
/// What a layer that casts rays calls. `rays.Tracing` answers.
pub service Rays {
    /// Says that this picture casts rays. Call it in `list`, before `render.Passes.list`. Rays are ready from `.Surface` on.
    fn join(mut plan: render.Plan);
    /// Says that a later picture may cast rays, and this one does not. Models then get their trees bit by bit, and nothing
    /// else is done. Call it in `list` too, in the place of `join`.
    fn expect(mut plan: render.Plan);
    /// How many models rays cannot meet yet, because they are on their way or have no tree.
    fn behind() -> u64;
    /// False when the graphics card had no room for the scene that rays need. `problems` says more, and `room` fails. Whoever
    /// can do without rays asks this first.
    fn works() -> bool;
    /// What to bind for `rays.slangh`. Call it in `run`.
    fn room() -> Room fails { gpu.Error };
    /// Who answers rays in this picture. A pass need not ask: the hits are the same.
    fn by() -> By;
    /// Says how rays are answered from now on. A game that is content with `Options {}` need not call it.
    fn set_options(how: Options);
    /// Adds a shape that the renderer does not know, and gives its number. The renderer's own models come by themselves.
    fn add_shape(move shape: Shape) -> u64;
    fn add_surface(surface: Surface) -> u32;
    /// Takes such a shape out. Things that still show it are left out.
    fn remove_shape(shape: u64);
    /// Says where such shapes stand, in the place of the last list.
    fn place(list: [Placed]);
    /// What was wrong with calls so far, oldest first. That rays gave up on the card is heard once in a second, so that line can come so much
    /// later than the picture with the holes.
    fn problems() -> Vec<str>;
    /// Forgets them, so that the next ones are told again.
    fn clear_problems();
}

/// Who answers rays.
@derive(Copy, Eq, Show)
pub enum By {
    /// The graphics card itself where it can, and trees everywhere else.
    Best
    /// Trees in compute shaders, on any card. For comparing the two.
    Trees
    /// The card itself. Where it cannot, trees answer and `problems` says so.
    Card
}

@derive(Copy)
pub struct Options {
    pub by: By = By.Best
    /// The most work of one frame.
    pub budget: Budget = Budget {}
    /// The most memory for pictures. With more of them, all get smaller.
    pub picture_bytes: u64 = 268435456
}

/// Keeps the shared ray scene for a host whose provide scope ends between pictures.
/// Close the renderer before releasing it, so its GPU resources and the scene's references end together.
pub fn keep_tracing() -> u64 fails { gpu.Error }

/// Releases kept ray state after its renderer and provide scopes have closed.
pub fn drop_tracing(kept: u64)

/// Answers rays. `platform.Native` holds it. Until a layer asks, its pass does nothing: it makes no buffer, no pipeline and no
/// tree.
pub layer Tracing: render.Passes, Rays needs { render.Passes, gpu.Driver, render.LayerState }
```

## `tree.blood`: Trees of boxes, so that a ray meets a few triangles instead of all

```blood
/// A box along the axes.
@derive(Copy, Eq)
pub struct Box3 {
    pub low: math.Vec3 = math.Vec3 { x: 1e30, y: 1e30, z: 1e30 }
    pub high: math.Vec3 = math.Vec3 { x: -1e30, y: -1e30, z: -1e30 }
}

pub fn Box3.join(a: Box3, b: Box3) -> Box3

/// The box around `a` and a point.
pub fn Box3.hold(a: Box3, p: math.Vec3) -> Box3

/// Whether it holds anything.
pub fn Box3.is_empty(b: Box3) -> bool

/// The box around a box that was turned, stretched and moved by three rows.
pub fn Box3.moved(b: Box3, m: [f32; 12]) -> Box3

/// Words in one node: the two boxes, the two children, and two that are free.
pub const NODE_WORDS: u64 = 16

/// Marks a child that is a run of things and not a node. Bits 28 to 30 hold how many, less one.
pub const LEAF: u32 = 0x8000_0000

/// Marks a child that is not there.
pub const NOBODY: u32 = 0xFFFF_FFFF

/// A tree. Node 0 is the root, and a child always comes after its parent.
pub struct Tree {
    /// `NODE_WORDS` a node: low x, high x, low y, high y of the first child, the same of the second, low z and high z
    /// of both, then the children.
    pub words: Vec<u32> = []
    /// The things in the order that leaves name them.
    pub order: Vec<u32> = []
}

/// The tree over some boxes, with at most `most` of them in a leaf.
pub fn Tree.over(boxes: Vec<Box3>, most: u64) -> Tree requires most >= 1 && most <= 8

/// How many nodes it has.
pub fn Tree.nodes(t: Tree) -> u64

/// The things of a leaf: the first, and how many.
pub fn leaf_of(child: u32) -> (u64, u64)

/// Writes a child of a node: its box and where it is.
pub fn set_child(mut words: Vec<u32>, node: u64, side: u64, b: Box3, child: u32)

/// The box of a child of a node.
pub fn box_of(words: Vec<u32>, node: u64, side: u64) -> Box3

/// Fits the boxes again after the things moved, and keeps the shape of the tree. `boxes` has one for each number that a
/// leaf names. Things that are gone have an empty box. A tree without an `order` names them itself.
pub fn Tree.refit(mut t: Tree, boxes: Vec<Box3>)

/// What a ray that meets the root box pays on average, in boxes and things looked at. Smaller is better.
pub fn Tree.cost(t: Tree) -> f32

/// How large a box inside the tree is, usually: the geometric mean of their areas. One very large thing makes the root as
/// large as itself, and `cost` then says that all the rest is next to nothing. It hardly changes this.
pub fn Tree.loose(t: Tree) -> f32

/// A tree that is built a little at a time: `step` until it says that it is done, then `finish`.
pub struct Builder {
    // private state
}

pub fn Builder.new(move boxes: Vec<Box3>, most: u64) -> Builder requires most >= 1 && most <= 8

/// Works until about `left` boxes have been looked at, and says whether the tree is done. `left` keeps what was not
/// needed. A build of `n` boxes looks at each about `2 * log2(n)` times.
pub fn Builder.step(mut b: Builder, mut left: u64) -> bool

/// The tree, once `step` has said that it is done.
pub fn Builder.finish(move b: Builder) -> Tree requires b.at.stage == .Done

/// A triangle for rays: a corner and the two sides from it.
@derive(Copy)
pub struct Tri { pub at: math.Vec3, pub a: math.Vec3, pub b: math.Vec3 }
pub fn Tri.of(p: math.Vec3, q: math.Vec3, r: math.Vec3) -> Tri
pub fn Tri.box(t: Tri) -> Box3

/// Where a ray meets the triangle, from either side: how far along `way`, and the weights of the second and third
/// corner. Möller and Trumbore, 1997.
pub fn Tri.meet(t: Tri, from_: math.Vec3, way: math.Vec3) -> Option<(f32, f32, f32)>

/// The nearest triangle on a ray, and how far it is. `tris` are in the order they had when the tree was built.
pub fn Tree.nearest(t: Tree, tris: Vec<Tri>, from_: math.Vec3, way: math.Vec3) -> Option<(u64, f32)>
```

## `walk.blood`: The walk of `rays.slangh` on the CPU, step for step, over the same words

```blood
/// The most that one ray may do. `rays.slangh` has the same number and says why.
pub const MOST_STEPS: u32 = 4096

/// The most cut-outs and panes that one ray may ask.
pub const MOST_ASKS: u32 = 1024

/// `Ray` in `rays.slangh`.
@derive(Copy)
pub struct Ray {
    pub from_: math.Vec3
    pub way: math.Vec3
    pub far: f32 = 1000.0
    pub meets: u32 = 1
    pub asks: u32 = 256
    pub steps: u32 = 1024
}

/// The three buffers as words.
pub struct Words {
    pub nodes: Vec<u32> = []
    pub corners: Vec<u32> = []
    pub facts: Vec<u32> = []
}

/// Takes in what a scene wants to send.
pub fn Words.take(mut w: Words, mut s: Scene)

/// What a ray met, and what it cost.
@derive(Copy)
pub struct Walked {
    pub met: bool
    pub far: f32
    pub thing: u32 = 0xFFFF_FFFF
    pub tri: u32 = 0xFFFF_FFFF
    /// Why it gave up: 0 when it did not, 1 after too many steps, 2 because a tree is broken, 3 after too many `asks`.
    pub lost: u32 = 0
    pub steps: u32 = 0
    /// The most that lay on its stack.
    pub deepest: u32 = 0
}

/// `rays_walk`, for the nearest hit or for `any`. It does not look at pictures: triangles that must be asked stop the ray, or
/// with `holes` they never do, which is the longest that a ray can go on.
pub fn Words.walk(w: Words, r: Ray, any: bool = false, holes: bool = false) -> Walked
```
