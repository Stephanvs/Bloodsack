# API of `nav`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Navigation and game AI for 2D and 3D games. The comment in [`package.blood`](package.blood) says how to begin. These are the 54 types and 136
functions of the package, in the namespace `nav`.

| File | What it holds |
|---|---|
| `walk` | Walkers, the ground they share, and the systems for a world |
| `level` | Levels that change, and obstacles |
| `voxel` | Triangles, bodies and detail |
| `mesh` | The mesh, places on it, links and rays |
| `route` | Finding a way, at once or over several frames |
| `grid` | Grids, their ways and flow fields |
| `crowd` | Making room for each other |
| `steer` | Steering wishes |
| `think` | Behaviour trees and scores |
| `sense` | Seeing, hearing and remembering |
| `sketch` | Pictures for finding mistakes |
| `problems` | What went wrong, in words |

## `walk.blood`: Walkers, the ground they share, and the systems for a world

```blood
/// The number of no polygon.
pub const NOWHERE: u32 = 4_294_967_295

/// What a walker is doing.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Travel {
    /// It has nowhere to go.
    Idle
    /// It is on its way.
    Walking
    /// It is crossing a link, off the mesh.
    Jumping
    /// It reached its goal, or came as close as the others there let it.
    Arrived
    /// There is no way to its goal, or it is not on the mesh. `Walker.why` says which.
    Lost
    /// There is no way to its goal, and it stands at the nearest place that can be reached. Only a walker with
    /// `nearest` ends so.
    Short
}

/// Something that walks the mesh.
@derive(Eq, sack.Component)
pub struct Walker {
    pub pos: math.Vec3
    pub speed: f32 = 3.0
    /// How wide it is among the others. The mesh keeps the radius of its `Body` from the walls.
    pub radius: f32 = 0.4
    /// How fast it moves, in plan. `step` writes it.
    pub velocity: math.Vec2 = math.Vec2.ZERO
    pub travel: Travel = Travel.Idle
    /// True while the game moves it, for example by physics. `step` then writes `velocity` and leaves `pos` alone.
    pub driven: bool = false
    /// Which kind of body it has: 0 for the ground's own mesh, or a number that `Ground.add_body` answered.
    pub body: u32 = 0
    /// Whether it goes to the nearest place that can be reached when there is no way to its goal.
    pub nearest: bool = false
    /// The polygon under it, or `NOWHERE` before the first step.
    pub poly: u32 = NOWHERE
    /// Which polygon had that number when it stepped on it.
    pub stamp: u32 = 0
    pub goal: math.Vec3 = math.Vec3.ZERO
    /// True while it waits for a way. It keeps to its old one meanwhile.
    pub waiting: bool = false
    /// Its place in the queue, or 0 when it has none yet.
    pub ticket: u64 = 0
    pub route: Route = Route {}
    /// The point of the route it walks to.
    pub next: u32 = 0
    /// The closest it has come to that point.
    pub closest: f32 = std.f32.INFINITY
    /// How many steps ago that was.
    pub stalled: u32 = 0
    /// How often it has given up a spot since it was sent.
    pub tries: u32 = 0
    /// Whether the place around its goal is full, and it touches one of those who stand there.
    pub held_up: bool = false
    /// How many changes of the mesh it knows about, and which state of the mesh that was.
    pub noticed: u64 = 0
    pub known: u64 = 0
}

/// Sends a walker somewhere. The way is found in one of the next steps. It keeps its place in the queue when
/// it is sent somewhere else while it waits.
pub fn Walker.go(mut w: Walker, goal: math.Vec3)

/// Stops a walker where it is.
pub fn Walker.halt(mut w: Walker)

/// What is wrong with a walker's own numbers, and what to do. `None` when nothing is. `nav.step` leaves such a walker
/// alone, and notes the same text in `Part.problems`.
pub fn Walker.fault(w: Walker, ground: Ground) -> Option<str>

/// Why a walker is `Lost` or `Short`, in words. Empty when it is neither.
pub fn Walker.why(w: Walker, ground: Ground) -> str

/// The mesh, the costs and the level for one more kind of body.
@derive(sack.Saved)
pub struct Layer {
    pub mesh: Mesh = Mesh.new()
    pub terrain: Terrain = Terrain {}
    pub level: Level = Level {}
}

/// What the walkers walk on.
///
/// `w.nav.ground = nav.Ground.of(soup, nav.Body { radius: 0.4 })` keeps the level with its mesh. Then `add_box` and
/// `remove` change it while the game runs, and `nav.step` builds the touched tiles again, `Traffic.tiles` in each step.
/// A game with a mesh of its own writes to `ground.mesh`, and that mesh stays as it is.
@derive(sack.Saved)
pub struct Ground {
    pub mesh: Mesh = Mesh.new()
    pub terrain: Terrain = Terrain {}
    /// What the mesh was built from. It is empty for a mesh that never changes.
    pub level: Level = Level {}
    /// The same level for other kinds of body: see `add_body`.
    pub more: Vec<Layer> = []
}

/// Ground for characters with this body, from the triangles of a level.
pub fn Ground.of(soup: Soup, body: Body, detail: Detail = Detail {}) -> Ground

/// How another kind of body gets about.
pub struct Gait {
    pub detail: Detail = Detail {}
    /// What it can enter and which links it can take.
    pub terrain: Terrain = Terrain {}
}

/// Builds the same level for another kind of body, with the obstacles and links it has now. It answers the number for
/// `Walker.body`: `let ogre = ground.add_body(nav.Body { radius: 1.2, height: 3.0 })`.
pub fn Ground.add_body(mut g: Ground, body: Body, how: Gait = Gait {}) -> u32

/// Puts a box into the level, for every kind of body. See `Level.add_box`.
pub fn Ground.add_box(mut g: Ground, lo: math.Vec3, hi: math.Vec3, how: Standing = Standing {}) -> ObstacleId

/// Puts an upright cylinder into the level, for every kind of body. See `Level.add_disc`.
pub fn Ground.add_disc(mut g: Ground, at: math.Vec3, radius: f32, height: f32, how: Standing = Standing {}) -> ObstacleId

/// Takes an obstacle away again. False when there is no such obstacle.
pub fn Ground.remove(mut g: Ground, id: ObstacleId) -> bool

/// Adds a link for every kind of body. It answers whether both ends are on the ground of the first one.
pub fn Ground.add_link(mut g: Ground, link: Link) -> bool

/// Gives a cell of ground that `Grid.to_ground` made another cost, 0 for a wall. The next steps build its tile again.
pub fn Ground.set_cell(mut g: Ground, c: Cell, cost: u32)

/// Builds waiting tiles again, at most `tiles` for each kind of body, and answers how many still wait. `nav.step` does it.
pub fn Ground.patch(mut g: Ground, tiles: u64) -> u64

/// Everything that was refused on this ground, oldest first for each mesh.
pub fn Ground.problems(g: Ground) -> Vec<str>

/// How requests for a way are served.
@derive(sack.Saved)
pub struct Traffic {
    /// How many nodes of the mesh the searches of one step may visit. A longer search goes on in the next step.
    pub budget: u64 = 2000
    /// How many changed tiles one step builds again, for each kind of body.
    pub tiles: u64 = 1
    /// How walkers avoid each other.
    pub manners: Manners = Manners {}
    /// How many nodes the last step visited. Never more than `budget`.
    pub spent: u64 = 0
    /// How many walkers still wait.
    pub queue: u64 = 0
    // private state
}

/// Everything this package stores. A game puts one in its world.
@derive(sack.Part)
pub struct Part {
    pub walker: sack.Store<Walker> = sack.Store.new()
    pub brain: sack.Store<Brain> = sack.Store.new()
    pub senses: sack.Store<Senses> = sack.Store.new()
    pub memory: sack.Store<Memory> = sack.Store.new()
    pub ground: Ground = Ground {}
    pub traffic: Traffic = Traffic {}
}

/// Everything that was refused or makes no sense, for a test and for a debug view: `assert w.nav.problems() == []`.
pub fn Part.problems(p: Part) -> Vec<str>

/// This package's systems. `step` runs them all.
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Part, mut cx: sack.Ctx)
}

/// Builds tiles again where the level changed.
pub fn patch_ground(mut ground: Ground, traffic: Traffic)

/// Finds ways for the walkers that wait, first come first served, until the budget of this step is spent. A search that
/// does not fit goes on in the next step.
pub fn find_ways(mut walker: sack.Store<Walker>, mut traffic: Traffic, ground: Ground)

/// Points every walker along its way, and then lets all of them make room for each other.
pub fn choose_velocities(mut walker: sack.Store<Walker>, ground: Ground, mut traffic: Traffic, time: sack.Time)

/// Moves every walker by its velocity. It slides along walls and never leaves the mesh, apart from a link. On ground with a
/// `Level` it stands exactly on the triangles.
pub fn move_walkers(mut walker: sack.Store<Walker>, ground: Ground, time: sack.Time)

/// Runs this package's systems in order: `nav.step(mut w.nav, mut cx)` in a fixed update.
pub fn step(mut part: Part, mut cx: sack.Ctx)

/// Copies where the walkers are to the engine's 2D transforms, and turns them the way they walk.
pub fn place_flat(mut cx: sack.Ctx, mut transform: sack.Store<sack.Transform2>, walker: sack.Store<Walker>)

/// Copies where the walkers are to the engine's 3D transforms, and lets them face the way they walk.
pub fn place_solid(mut cx: sack.Ctx, mut transform: sack.Store<sack.Transform3>, walker: sack.Store<Walker>)

/// The ground a grid describes, for characters that walk straight lines and not from cell to cell. Cell
/// `(x, y)` covers `x` to `x + 1` and `y` to `y + 1`, times `cell`, on the mesh's `x` and `z`.
pub fn Grid.to_ground(g: Grid, cell: f32) -> Ground
```

## `level.blood`: Levels that change, and obstacles

```blood
/// Names an obstacle of one level.
@derive(Copy, Eq, Show, sack.Dump, sack.Saved)
pub struct ObstacleId {
    // private state
}

/// The makings of a mesh. Keep it beside the mesh when the level can change.
///
/// ```blood
/// let level = nav.Level.new(soup, nav.Body {})
/// let mesh = level.build()
/// let crate = level.add_box(math.Vec3.new(4.0, 0.0, 4.0), math.Vec3.new(5.0, 1.0, 5.0))
/// // In every step: build at most one tile again. It answers how many still wait.
/// let left = level.patch(mut mesh, 1)
/// let _ = level.remove(crate)
/// ```
///
/// In a world, `Ground.of` keeps a level with its mesh, and `nav.step` patches it.
@derive(sack.Saved)
pub struct Level {
    // private state
}

/// Prepares a level for characters with this body: `nav.Level.new(soup, nav.Body { radius: 0.5 }, cell: 0.25)`.
///
/// When something makes no sense, the level is empty and `problems` says why.
pub fn Level.new(soup: Soup, body: Body, detail: Detail = Detail {}) -> Level

/// What was wrong with this level and with what was asked of it, oldest first, at most 32.
pub fn Level.problems(l: Level) -> Vec<str>

/// How many tiles the level has.
pub fn Level.len(l: Level) -> u64

/// How many tiles wait for `patch`.
pub fn Level.waiting(l: Level) -> u64

/// Builds the mesh of the whole level, with every obstacle that is in it.
pub fn Level.build(mut l: Level) -> Mesh

/// Builds a mesh for characters with this body: `soup.build(nav.Body { radius: 0.5 }, cell: 0.25)`. The
/// mesh covers only ground where the whole body fits. When something makes no sense the mesh is empty, and
/// `Mesh.problems` says why.
///
/// For a level that changes while the game runs, keep a `Level` or a `Ground`.
pub fn Soup.build(s: Soup, body: Body, detail: Detail = Detail {}) -> Mesh

/// Builds the tiles that wait again, at most `tiles` of them, and puts them into the mesh that `build` gave. It answers
/// how many still wait. Polygons outside those tiles keep their numbers.
pub fn Level.patch(mut l: Level, mut m: Mesh, tiles: u64) -> u64

/// How an obstacle stands in a level.
@derive(Copy)
pub struct Standing {
    /// The angle it is turned by, in radians, from x towards z.
    pub angle: f32 = 0.0
    /// Whether characters may walk on its top, when it is no higher than a step or a ramp leads there.
    pub stand: bool = false
    /// The area number of its top.
    pub area: u32 = 0
}

/// Puts a box into the level. The tiles it touches wait for `patch`. A box that is no higher than a step does not stop
/// anybody.
pub fn Level.add_box(mut l: Level, lo: math.Vec3, hi: math.Vec3, how: Standing = Standing {}) -> ObstacleId

/// Puts an upright cylinder into the level. `at` is the middle of its foot.
pub fn Level.add_disc(mut l: Level, at: math.Vec3, radius: f32, height: f32, how: Standing = Standing {}) -> ObstacleId

/// Takes an obstacle away. The tiles it touched wait for `patch`. It answers false when the level has no such obstacle.
pub fn Level.remove(mut l: Level, id: ObstacleId) -> bool

/// The exact height of the ground under a place of the mesh, where the mesh itself is only close. `None` when the level
/// has no surface there, as one from a grid.
pub fn Level.height(l: Level, at: math.Vec3) -> Option<f32>
```

## `voxel.blood`: Triangles, bodies and detail

```blood
/// Triangles in no order: the level as the builder sees it. A triangle that is anticlockwise from
/// above faces up and can be walked on.
@derive(sack.Dump)
pub struct Soup {
    pub points: Vec<math.Vec3> = []
    /// Three places in `points` per triangle.
    pub triangles: Vec<u32> = []
    /// The area number of each triangle.
    pub areas: Vec<u32> = []
    /// Which closed solid each triangle belongs to. 0, or a missing entry, is an open surface.
    pub solids: Vec<u32> = []
}

/// Adds a triangle of an open surface.
pub fn Soup.add_triangle(mut s: Soup, a: math.Vec3, b: math.Vec3, c: math.Vec3, area: u32)

/// Adds a closed shape, such as a rock or a wall. No floor is found inside it. `triangles` holds three
/// places in `points` each, anticlockwise from outside.
pub fn Soup.add_solid(mut s: Soup, points: Vec<math.Vec3>, triangles: Vec<u32>, area: u32)

/// Adds a flat or sloped four-sided floor. Its corners are anticlockwise from above.
pub fn Soup.add_quad(mut s: Soup, a: math.Vec3, b: math.Vec3, c: math.Vec3, d: math.Vec3, area: u32)

/// Adds a solid box. Its top can be walked on.
pub fn Soup.add_box(mut s: Soup, lo: math.Vec3, hi: math.Vec3, area: u32)

/// Adds a solid upright column with sixteen sides, such as a pillar or a tree. `at` is the middle of its foot.
pub fn Soup.add_column(mut s: Soup, at: math.Vec3, radius: f32, height: f32, area: u32)

/// The size of the characters that will use a mesh.
@derive(Copy, Eq, sack.Dump)
pub struct Body {
    /// How far the mesh keeps from walls and ledges.
    pub radius: f32 = 0.4
    /// The headroom a floor needs.
    pub height: f32 = 1.8
    /// The highest step it climbs without a jump.
    pub step: f32 = 0.4
    /// The steepest ground it walks on, in radians.
    pub slope: f32 = 0.8
}

/// How finely a mesh is built.
@derive(Copy, Eq, sack.Dump)
pub struct Detail {
    /// The side of a voxel in plan. Half the radius is a good start.
    pub cell: f32 = 0.2
    /// The height of a voxel.
    pub rise: f32 = 0.1
    /// How many voxels of walkable ground a straight wall may cut off.
    pub cut: f32 = 1.5
    /// How far a polygon's edge may leave the ground, in units.
    pub bend: f32 = 0.2
    /// A tile is this many voxels wide. Polygons end at the borders of tiles, and `Level.patch` builds whole tiles.
    pub chunk: u32 = 32
}
```

## `mesh.blood`: The mesh, places on it, links and rays

```blood
/// A place on a mesh. `Mesh.locate` answers one.
@derive(Copy, Eq, sack.Dump)
pub struct Spot {
    /// The number of the polygon it lies on.
    pub poly: u32
    pub pos: math.Vec3
    /// Says which polygon of which mesh had that number. `locate` fills it in. A spot that is written by hand
    /// leaves it 0, and then only its place is checked.
    pub stamp: u32 = 0
}

/// A walkable surface of convex polygons.
///
/// Polygons have numbers from 0 to `len`. When `Level.patch` replaces a part of the mesh, numbers become free
/// and are given out again, and every polygon that gets one has a stamp of its own. So a `Spot` from before
/// the change, or from another mesh, is refused and never means the wrong polygon.
@derive(sack.Saved)
pub struct Mesh {
    // private state
}

/// What ground costs to walk on, by area number, and which links may be taken, by their kind.
///
/// An area past the end costs 1. An area that costs 0 cannot be entered. Two kinds of character share a mesh
/// with a `Terrain` each: a door that only guards may pass costs others 0.
@derive(sack.Dump)
pub struct Terrain {
    pub cost: Vec<f32> = []
    /// By kind of link: what its cost is multiplied by. 0 is a link that this character cannot take. A kind past the
    /// end counts once.
    pub links: Vec<f32> = []
}

/// A mesh with nothing on it.
pub fn Mesh.new() -> Mesh

/// Builds a mesh from convex polygons over shared points. Two polygons are neighbours where they
/// have the same two points in a row. `areas` holds one number per polygon, and an empty list means 0.
///
/// A polygon that cannot be used keeps its number and has no surface, and `Mesh.problems` says why.
pub fn Mesh.from_polygons(points: Vec<math.Vec3>, polygons: Vec<Vec<u32>>, areas: Vec<u32> = []) -> Mesh

/// How many polygon numbers there are. On a mesh that was patched some of them can be free, and `outline` is empty
/// for those.
pub fn Mesh.len(m: Mesh) -> u64

/// How many polygons there are.
pub fn Mesh.count(m: Mesh) -> u64

/// The corners of a polygon, anticlockwise in plan. Empty when there is no such polygon.
pub fn Mesh.outline(m: Mesh, poly: u32) -> Vec<math.Vec3>

/// The area number of a polygon, or `NOWHERE` when there is no such polygon.
pub fn Mesh.area_of(m: Mesh, poly: u32) -> u32

/// Gives a polygon another area number, for a door that shuts or a floor that burns. Walkers that are already on
/// their way notice within a third of a second. A polygon that does not exist is a problem in `problems`.
pub fn Mesh.set_area(mut m: Mesh, poly: u32, area: u32)

/// The edges with no polygon on the other side, as pairs of points.
pub fn Mesh.walls(m: Mesh) -> Vec<(math.Vec3, math.Vec3)>

/// The place on the mesh nearest to `at`, no further away than `reach`. On a mesh with several floors
/// it is the nearest floor. `None` also when a number is not finite.
pub fn Mesh.locate(m: Mesh, at: math.Vec3, reach: f32) -> Option<Spot>

/// A way between two places that the surface does not join, such as a jump, a ladder or a teleporter.
@derive(Copy, Eq, sack.Dump)
pub struct Link {
    pub from: math.Vec3
    pub to: math.Vec3
    /// What taking it costs, in units of plain walking.
    pub cost: f32
    pub both_ways: bool = false
    /// How far each end may be from the mesh.
    pub reach: f32 = 1.0
    /// The game's own number for what it takes to cross it. `Terrain.links` says who can.
    pub kind: u32 = 0
}

/// Adds a link: `m.add_link(from: ledge, to: ground, cost: 2.0)`. It answers false, and adds nothing,
/// when an end is not on the mesh, and `problems` says which.
///
/// When `Level.patch` changes the ground under an end, the link is found again there. While an end has no ground,
/// nobody takes it.
pub fn Mesh.add_link(mut m: Mesh, link: Link) -> bool

/// How many links there are, with those that have no ground now.
pub fn Mesh.link_count(m: Mesh) -> u64

/// Takes away every link that `out` answers true for.
pub fn Mesh.remove_links(mut m: Mesh, out: Link -> bool)

/// Where a ray along the surface ended.
@derive(Copy)
pub struct Ray {
    /// The last place it reached.
    pub end: Spot
    /// True when a wall stopped it.
    pub blocked: bool
    /// How much of the way it covered, from 0 to 1.
    pub share: f32
    /// The direction in plan of the wall that stopped it, or zero.
    pub wall: math.Vec2 = math.Vec2.ZERO
}

/// Walks straight from `from` towards `to` along the surface, until it arrives or a wall stops it. A ray
/// that touches the corner of a wall, or runs along a wall, goes on.
///
/// From a spot that is not on this mesh it is stopped at once, and `Mesh.fault` says why.
pub fn Mesh.ray(m: Mesh, from: Spot, to: math.Vec3) -> Ray

/// Moves towards `to` along the surface and slides along the walls in the way. The answer is always on
/// the mesh. From a spot that is not on this mesh nothing moves.
pub fn Mesh.slide(m: Mesh, from: Spot, to: math.Vec3) -> Spot

/// Adds the walls within `reach` of a place that belong to the surface around it. A wall of another floor, or behind a
/// wall, is left out.
pub fn Mesh.walls_near(m: Mesh, from: Spot, reach: f32, mut out: Vec<(math.Vec3, math.Vec3)>)

/// A number that differs when two meshes differ, also in how their polygons are numbered, for a dump that cannot list
/// every polygon.
pub fn Mesh.checksum(m: Mesh) -> u64
```

## `route.blood`: Finding a way, at once or over several frames

```blood
/// A way over a mesh.
@derive(Eq, sack.Dump)
pub struct Route {
    /// The corners of the way, with both ends.
    pub points: Vec<math.Vec3> = []
    /// The places in `points` where a link starts. It ends at the next point.
    pub jumps: Vec<u32> = []
    /// What the way costs: its length times the cost of the ground, and the cost of the links.
    pub cost: f32 = 0.0
    /// How far the end of the way is from the goal. 0 for a way that reaches it. Only `find_near` and a walker with
    /// `nearest` answer a way that does not.
    pub short_by: f32 = 0.0
}

/// How long the way is.
pub fn Route.length(r: Route) -> f32

/// How a search stands.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Answer {
    /// Nothing was asked yet.
    Idle
    /// It is not over. Call `advance` again.
    Searching
    /// There is a way. `take` hands it over.
    Found
    /// Both places are good, and no way leads from one to the other.
    NoWay
    /// It could not be asked like that. `why` says what is wrong.
    Refused
}

/// A search and the memory it works in. Keep one and use it again, for any mesh. Then a search allocates only its
/// answer.
///
/// `find` does it all at once. To spread a long search over frames, `begin` it, `advance` it by some nodes in every
/// frame until the answer is not `Searching`, and `take` the way. Both give the same way.
@derive(sack.Saved)
pub struct MeshSearch {
    /// How the search stands.
    pub answer: Answer = Answer.Idle
    /// How many nodes the last search visited.
    pub visited: u64 = 0
    // private state
}

/// Empty working memory.
pub fn MeshSearch.new() -> MeshSearch

/// The way from one place to another. `None` when no way exists, and when the question makes no sense. `answer` tells
/// the two apart, and `why` says it in words.
///
/// It is the shortest there is when all ground costs the same, also with links and with shut doors. Where costs
/// differ it is what `cheapest` finds.
pub fn MeshSearch.find(mut s: MeshSearch, m: Mesh, from: Spot, to: Spot, terrain: Terrain = Terrain {}) -> Option<Route>

/// `find`, but when no way exists it answers the way to the place nearest to the goal that can be reached. `short_by`
/// of the route says how far that is from the goal.
pub fn MeshSearch.find_near(mut s: MeshSearch, m: Mesh, from: Spot, to: Spot, terrain: Terrain = Terrain {}) -> Option<Route>

/// The shortest way in plan between two places, as if all ground cost 1. It takes links.
pub fn MeshSearch.shortest(mut s: MeshSearch, m: Mesh, from: Spot, to: Spot) -> Option<Route>

/// The cheapest way through points of the shared edges (A*), pulled tight. `find` uses it where ground costs differ. A
/// better way can cross an edge elsewhere, so the answer is not always the best there is.
pub fn MeshSearch.cheapest(mut s: MeshSearch, m: Mesh, from: Spot, to: Spot, terrain: Terrain) -> Option<Route>

/// Begins a search. It answers `Searching`, `NoWay` when that is plain at once, or `Refused`.
pub fn MeshSearch.begin(mut s: MeshSearch, m: Mesh, from: Spot, to: Spot, terrain: Terrain = Terrain {}) -> Answer

/// Begins a search that settles for the nearest place that can be reached.
pub fn MeshSearch.begin_near(mut s: MeshSearch, m: Mesh, from: Spot, to: Spot, terrain: Terrain = Terrain {}) -> Answer

/// Goes on with a search for at most `nodes` nodes. The mesh must be the one it began on. When that has changed
/// since, the search is `Refused`, and `why` says so.
pub fn MeshSearch.advance(mut s: MeshSearch, m: Mesh, nodes: u64) -> Answer

/// Hands over the way that was found. `None` when there is none, or none yet.
pub fn MeshSearch.take(mut s: MeshSearch) -> Option<Route>

/// Why there is no way, in words. Empty when there is one, or when the search is not over.
pub fn MeshSearch.why(s: MeshSearch) -> str
```

## `grid.blood`: Grids, their ways and flow fields

```blood
/// The cost of a step to a side neighbour into a cell of cost 1. Costs are whole numbers, so two
/// ways of the same length compare equal.
pub const STRAIGHT: u64 = 1000

/// The cost of a step to a corner neighbour into a cell of cost 1.
pub const DIAGONAL: u64 = 1414

/// One cell of a grid.
@derive(Copy, Eq, Show, sack.Dump)
pub struct Cell { pub x: u32, pub y: u32 }

/// Shorthand for a cell.
pub fn Cell.at(x: u32, y: u32) -> Cell

/// The cell that a place is in. The grid begins at the origin, and its cells are `size` wide. A place to the left of the grid or
/// below it is in a cell that no grid has, so `Grid.open` says no.
pub fn Cell.of(p: math.Vec2, size: f32 = 1.0) -> Cell

/// The middle of a cell.
pub fn Cell.middle(c: Cell, size: f32 = 1.0) -> math.Vec2

/// How many neighbours a step can reach.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Moves { Four, Eight }

/// When a step to a corner neighbour is allowed, by the two cells beside it.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Corners {
    /// Both must be open. A character with a body never clips a wall.
    BothOpen
    /// One must be open.
    OneOpen
    /// They do not matter.
    Free
}

/// How a character moves on a grid.
@derive(Copy, Eq, Show, sack.Dump)
pub struct GridRules {
    pub moves: Moves = Moves.Eight
    pub corners: Corners = Corners.BothOpen
}

/// A rectangle of cells. A cost of 0 is a wall. Any other cost multiplies the length of a step into
/// the cell.
@derive(sack.Dump)
pub struct Grid {
    // private state
}

/// An open grid where every cell costs 1.
pub fn Grid.new(width: u32, height: u32) -> Grid

/// A grid from a drawing. `#` is a wall, a digit from 1 to 9 is a cost, and anything else costs 1.
/// The first row is `y` 0.
pub fn Grid.parse(rows: Vec<str>) -> Grid

/// How many cells wide the grid is.
pub fn Grid.width(g: Grid) -> u32

/// How many cells high the grid is.
pub fn Grid.height(g: Grid) -> u32

/// True when the cell is on the grid and is not a wall.
pub fn Grid.open(g: Grid, c: Cell) -> bool

/// What the cell costs to enter. 0 for a wall and for a cell off the grid.
pub fn Grid.cost_at(g: Grid, c: Cell) -> u32

/// Sets what a cell costs to enter. 0 makes it a wall. Does nothing off the grid.
pub fn Grid.set_cost(mut g: Grid, c: Cell, cost: u32)

/// A way through a grid.
@derive(Eq, Show)
pub struct GridPath {
    /// Every cell on the way, with both ends.
    pub cells: Vec<Cell>
    /// The sum of the steps, in units where `STRAIGHT` is one cell.
    pub cost: u64
}

/// The memory a grid search works in. Keep one and use it again, and a search allocates only its
/// answer.
pub struct GridSearch {
    /// How many cells the last search visited.
    pub visited: u64 = 0
    // private state
}

/// Empty working memory.
pub fn GridSearch.new() -> GridSearch

/// What is wrong with a question, in words. Empty when both cells are open. Then `None` from `find` means that no way leads
/// from one to the other.
pub fn GridSearch.why(_s: GridSearch, g: Grid, from: Cell, to: Cell) -> str

/// The cheapest way between two cells (A*). `None` when an end is a wall or no way exists.
pub fn GridSearch.find(mut s: GridSearch, g: Grid, from: Cell, to: Cell, rules: GridRules) -> Option<GridPath>

/// `GridSearch.find` with working memory of its own, for a single query.
pub fn Grid.path(g: Grid, from: Cell, to: Cell, rules: GridRules = GridRules {}) -> Option<GridPath>

/// True when the straight line between two cell centres touches only open cells of one cost. A line
/// that passes exactly through a corner needs both cells beside it.
pub fn Grid.sees(g: Grid, a: Cell, b: Cell) -> bool

/// The corners of a way through a grid, with the cells between them dropped wherever a straight line
/// is clear. The result is never longer, and it never leaves cheap ground for dear ground.
pub fn Grid.smooth(g: Grid, cells: Vec<Cell>) -> Vec<Cell>

/// For every cell, the next cell on the cheapest way to the nearest goal. One field serves any
/// number of characters that share the goals.
@derive(sack.Dump)
pub struct Flow {
    // private state
}

/// Builds the flow field towards `goals`. Goals that are walls are skipped.
pub fn Grid.flow(g: Grid, goals: Vec<Cell>, rules: GridRules = GridRules {}) -> Flow

/// What the way from here to the nearest goal costs. `None` when there is none.
pub fn Flow.cost_from(f: Flow, c: Cell) -> Option<u64>

/// The next cell on the way. A goal answers itself. `None` when no goal can be reached.
pub fn Flow.next(f: Flow, c: Cell) -> Option<Cell>

/// The unit direction to walk in from here. Zero at a goal and where no goal can be reached.
pub fn Flow.direction(f: Flow, c: Cell) -> math.Vec2

/// The unit direction to walk in from a place: towards the middle of the next cell on the way, and in the goal's own cell towards its
/// middle. Zero where no goal can be reached. The cells are `size` wide.
pub fn Flow.way(f: Flow, p: math.Vec2, size: f32 = 1.0) -> math.Vec2

/// Whether a body that is `2 * half` wide and high has room at a place: every cell that it touches is open.
pub fn Grid.fits(g: Grid, p: math.Vec2, half: f32, size: f32 = 1.0) -> bool

/// Where a body that is `2 * half` wide and high ends when it goes from a place by a step. It stops at a wall and slides along it,
/// however long the step is: `t.pos = grid.slide(t.pos, v.scale(time.dt), 0.3)`. One that stands in a wall already walks out.
pub fn Grid.slide(g: Grid, from: math.Vec2, by: math.Vec2, half: f32, size: f32 = 1.0) -> math.Vec2
```

## `crowd.blood`: Making room for each other

```blood
/// One character, as the others see it.
@derive(Copy, Eq, sack.Dump)
pub struct Mover {
    pub pos: math.Vec2
    pub velocity: math.Vec2 = math.Vec2.ZERO
    /// The velocity it would like.
    pub wish: math.Vec2 = math.Vec2.ZERO
    pub radius: f32 = 0.4
    pub speed: f32 = 3.0
    /// True when it would rather wait than walk round whoever is in the way, as near its goal.
    pub calm: bool = false
    /// True when it has not come closer for a while. Somebody who only stands in its way then steps aside.
    pub pressing: bool = false
    /// How high it stands. Others far above or below do not count.
    pub height: f32 = 0.0
}

/// How characters avoid each other.
@derive(Copy, Eq, sack.Dump)
pub struct Manners {
    /// How many seconds ahead they look.
    pub ahead: f32 = 1.0
    /// How many seconds ahead when one of the two only stands there. It will not come closer by itself, so a walker may
    /// pass near it.
    pub ahead_still: f32 = 0.3
    /// How far away someone still matters.
    pub range: f32 = 6.0
    /// How many of the nearest others count.
    pub count: u32 = 10
    /// Others that stand this much higher or lower are on another floor.
    pub headroom: f32 = 1.5
    /// How far a wish turns to the right, in radians, as soon as somebody is in the way. Everyone then passes on
    /// the same side.
    pub lean: f32 = 0.7
    /// How much further a wish may turn, in radians, the less of it is left. Characters that block each
    /// other in a ring then walk round it instead of standing still.
    pub detour: f32 = 0.4
}

/// A wall that one mover must not cross. The mover's centre may touch it, so it already keeps the body's radius from
/// the real wall, as the edge of a mesh does.
@derive(Copy, sack.Dump)
pub struct Fence {
    /// The mover's place in the list of movers.
    pub who: u32
    pub a: math.Vec2
    pub b: math.Vec2
}

/// Why a mover cannot be steered, and what to do. `None` when it can.
pub fn Mover.fault(m: Mover) -> Option<str>

/// The velocity for each mover for the next `dt` seconds. The answer has the order of `movers`.
///
/// A mover that makes no sense gets the velocity 0, and the others do not see it. `Mover.fault` says why. With a `dt` that
/// is not above 0 nobody moves. A game with many movers keeps a `Crowd`, which uses its memory again.
pub fn avoid(movers: Vec<Mover>, dt: f32, manners: Manners = Manners {}) -> Vec<math.Vec2>

/// `avoid` between walls. `fences` is sorted by mover. Nobody is pushed through a wall, whoever is in the way.
pub fn avoid_fenced(movers: Vec<Mover>, fences: Vec<Fence>, dt: f32, manners: Manners) -> Vec<math.Vec2>

/// Movers with the memory that avoiding each other needs, as a field of a world: `pub crowd: nav.Crowd = nav.Crowd.new()`. In
/// every step: `clear`, `add` each mover, `choose_all`, and read `chosen`. After the first steps it asks for no more memory.
/// The comment of the package has a whole game with one.
@derive(sack.Saved)
pub struct Crowd {
    /// The velocities that `choose_all` found, in the order the movers were added in.
    pub chosen: Vec<math.Vec2> = []
    /// Whether the mover touches somebody without a wish who is in the way of its own.
    pub held_up: Vec<bool> = []
    // private state
}

/// A crowd without movers.
pub fn Crowd.new() -> Crowd

/// Takes all movers out, and keeps the memory.
pub fn Crowd.clear(mut c: Crowd)

/// Adds a mover. Its velocity will be `chosen[n]` for the `n`th one added, counted from 0.
pub fn Crowd.add(mut c: Crowd, m: Mover)

/// Adds the walls of a mesh within `reach` of the mover that was added last.
pub fn Crowd.add_walls(mut c: Crowd, m: Mesh, at: Spot, reach: f32)

/// Finds the velocity of every mover for the next `dt` seconds.
pub fn Crowd.choose_all(mut c: Crowd, dt: f32, manners: Manners = Manners {})

/// Whether those who stand around a place fill it so far that a mover with this radius, `gap` away from it, is as near as it
/// gets. It looks at the movers of the last `choose_all`.
pub fn Crowd.is_full(c: Crowd, at: math.Vec2, gap: f32, radius: f32) -> bool
```

## `steer.blood`: Steering wishes

```blood
/// A place in space as the plan sees it: `x` and `z`.
pub fn plan(p: math.Vec3) -> math.Vec2

/// A place of a 2D game on a mesh: `y` becomes `z`, and the height is 0.
pub fn ground(p: math.Vec2) -> math.Vec3

/// Straight at the target at full speed.
/// For an enemy that chases without pathfinding: set its velocity to this wish, then move it in `fixed_update`.
/// Try: let velocity = nav.seek(at, target, 3.0)
pub fn seek(pos: math.Vec2, target: math.Vec2, speed: f32) -> math.Vec2

/// Straight away from the threat at full speed.
pub fn flee(pos: math.Vec2, threat: math.Vec2, speed: f32) -> math.Vec2

/// At the target, and slower the closer it is within `slow` units.
pub fn arrive(pos: math.Vec2, target: math.Vec2, speed: f32, slow: f32) -> math.Vec2

/// A walk with no aim. `heading` is the character's own, in radians, and turns by at most `turn` a call.
pub fn wander(mut heading: f32, mut rng: sack.Rng, turn: f32, speed: f32) -> math.Vec2

/// Away from everyone within `range`, more strongly from those close by. Never faster than `speed`.
pub fn separation(pos: math.Vec2, others: Vec<math.Vec2>, range: f32, speed: f32) -> math.Vec2

/// The next corner of a way to walk at. `next` is the character's own place in the way. It moves on once
/// a corner is within `reach`. The last corner stays the answer.
pub fn follow(points: Vec<math.Vec3>, mut next: u32, pos: math.Vec2, reach: f32) -> Option<math.Vec3>

/// Turns the velocity towards the wish by at most `change` units a second in `dt` seconds.
pub fn accelerate(velocity: math.Vec2, wish: math.Vec2, change: f32, dt: f32) -> math.Vec2
```

## `think.blood`: Behaviour trees and scores

```blood
/// How a step of a behaviour tree went.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Status { Running, Success, Failure }

/// The answer to a condition: `nav.whether(health < 2)`.
pub fn whether(yes: bool) -> Status

/// A behaviour tree as a game writes it. `C` is the game's enum of conditions and `A` its enum of actions.
pub enum Plan<C, A> {
    /// Succeeds or fails at once, by the game's answer.
    When(C)
    /// Runs one of the game's actions until the game says it is over.
    Do(A)
    /// One after the other. Fails with the first that fails. Goes on where it was.
    Sequence(Vec<Plan<C, A>>)
    /// Tries one after the other. Succeeds with the first that succeeds. Goes on where it was.
    Select(Vec<Plan<C, A>>)
    /// `Select` that starts from the first on every tick, and stops a later one when an earlier one takes over.
    Priority(Vec<Plan<C, A>>)
    /// Up to 32 at once. Succeeds once `need` have, and fails once that is out of reach. Then stops the rest.
    Parallel { need: u32, all: Vec<Plan<C, A>> }
    /// Runs the plan while the condition holds. Checks on every tick, and stops the plan when it no longer does.
    /// Like every `plan` below, it is a list that runs as a sequence.
    While { check: C, plan: Vec<Plan<C, A>> }
    /// Swaps success and failure of a sequence.
    Not(Vec<Plan<C, A>>)
    /// Runs the plan again after each success, `times` in all. 0 is for ever. Fails when the plan fails.
    Repeat { times: u32, plan: Vec<Plan<C, A>> }
    /// Fails, and stops the plan, when it takes more than this many ticks.
    Timeout { ticks: u32, plan: Vec<Plan<C, A>> }
    /// Fails for this many ticks after the plan has ended.
    Cooldown { ticks: u32, plan: Vec<Plan<C, A>> }
}

/// What a tree asks of the game.
@derive(Copy, Eq)
pub enum Ask<C, A> {
    /// Does this hold? Answer with `nav.whether`.
    Check(C)
    /// Do this for one tick. `first` is true on the tick it starts.
    Run { act: A, first: bool }
    /// Stop doing this, because something else took over. The answer is not used.
    Stop(A)
}

/// A behaviour tree, ready to run. Many characters share one, and each has a `Brain` of its own.
pub struct Tree<C, A> {
    // private state
}

/// What one character is in the middle of. It belongs to one tree. A step's number is its place in the order
/// the plan is written in.
@derive(Eq, sack.Component)
pub struct Brain {
    /// By step: whether it is running.
    pub running: Vec<bool> = []
    /// By step: the child it is at, how often it has repeated, or which children have ended.
    pub place: Vec<u32> = []
    /// By step: a tick to wait for, or which children have succeeded.
    pub until: Vec<u64> = []
}

/// Prepares a plan to run.
pub fn Tree.new<C: Copy, A: Copy>(move plan: Plan<C, A>) -> Tree<C, A> from

/// How many steps the tree has.
pub fn Tree.len<C, A>(t: Tree<C, A>) -> u64

/// What cannot work in the plan as it is written, for a test: `assert guard_mind().problems() == []`. Steps are numbered in
/// the order they are written, from 0.
pub fn Tree.problems<C: Copy, A: Copy>(t: Tree<C, A>) -> Vec<str>

/// Runs the tree for one tick. `now` is the tick number, `time.tick`. The game answers in one `match`:
///
/// `tree.tick(mut brain, time.tick) { ask => match ask { .Check(.Hurt) => nav.whether(hp < 2), .. } }`
pub fn Tree.tick<C: Copy, A: Copy>(t: Tree<C, A>, mut b: Brain, now: u64, answer: Ask<C, A> -> Status) -> Status

/// What one step of a tree did in one tick.
@derive(Copy, Eq)
pub struct Told {
    /// The number of the step, in the order the plan is written.
    pub step: u32
    pub status: Status
}

/// `tick` that also tells what every step it looked at answered, for finding out why a character did what it did. Steps
/// come in the order they ended. `Tree.story` turns it into text.
pub fn Tree.tick_told<C: Copy, A: Copy>(t: Tree<C, A>, mut b: Brain, now: u64, mut told: Vec<Told>, answer: Ask<C, A> -> Status) -> Status

/// The plan as text, one line for each step, with what the step answered in the tick that `told` is from. A step without an
/// answer was not looked at.
///
/// ```text
/// Priority: Running
/// While SeesThief: Failure
/// Do Chase
/// Do GoThere: Running
/// ```
pub fn Tree.story<C: Show, A: Show>(t: Tree<C, A>, told: Vec<Told>) -> str

/// Stops whatever is running, and asks the game to stop its actions. For a character that is stunned or dies.
pub fn Tree.stop<C: Copy, A: Copy>(t: Tree<C, A>, mut b: Brain, answer: Ask<C, A> -> Status)

/// How an input between 0 and 1 becomes a score between 0 and 1.
@derive(Copy)
pub enum Curve {
    /// The more, the better.
    Rising
    /// The less, the better.
    Falling
    /// Low until the input is large. The number is the power, 2 or more.
    Late(f32)
    /// High until the input is large.
    Early(f32)
    /// 0 below the mark and 1 from the mark on.
    From(f32)
    /// An S around `middle`. A larger `steep` makes it sharper.
    Around { middle: f32, steep: f32 }
}

/// The score a curve gives an input. An input outside 0 to 1 is brought inside first.
pub fn Curve.at(c: Curve, x: f32) -> f32

/// One reason for or against a choice. `I` is the game's enum of inputs.
@derive(Copy)
pub struct Reason<I> {
    pub input: I
    pub curve: Curve
}

/// Something a character could do, and why.
pub struct Choice<I, A> {
    pub act: A
    pub reasons: Vec<Reason<I>>
    pub weight: f32 = 1.0
}

/// The best choice and its score.
@derive(Copy, Eq)
pub struct Pick<A> {
    pub act: A
    /// Its place in the list of choices.
    pub index: u32
    pub score: f32
}

/// Scores every choice and returns the best. A choice's score is its weight times the geometric mean of its
/// reasons, so one reason at 0 rules it out and a long list is not at a disadvantage. The choice in
/// `current` gets `loyalty` on top, which stops a character from changing its mind every tick. `None` when
/// everything scores 0. The first of two equals wins.
pub fn choose_best<I: Copy, A: Copy>(choices: Vec<Choice<I, A>>, current: Option<u32>, loyalty: f32, read: I -> f32) -> Option<Pick<A>>
```

## `sense.blood`: Seeing, hearing and remembering

```blood
/// How well a character sees and hears.
@derive(Copy, Eq, sack.Component)
pub struct Senses {
    /// How far it sees.
    pub sight: f32 = 12.0
    /// Half the angle of its view, in radians.
    pub half_angle: f32 = 1.0
    /// It notices anything this close, also behind its back.
    pub near: f32 = 1.0
    /// How sharp its ears are. 1 is normal and 0 is deaf.
    pub hearing: f32 = 1.0
    /// How many ticks it remembers.
    pub memory: u32 = 300
}

/// Whether `target` is inside the view, before anything that may stand in the way. `facing` need not be a unit
/// vector.
pub fn Senses.in_view(s: Senses, eye: math.Vec3, facing: math.Vec3, target: math.Vec3) -> bool

/// Whether it hears a sound that carries `loudness` units to a normal ear.
pub fn Senses.hears(s: Senses, ear: math.Vec3, source: math.Vec3, loudness: f32) -> bool

/// The sense a memory came from.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Sense { Sight, Hearing }

/// The last a character knows about someone.
@derive(Copy, Eq, sack.Dump)
pub struct Trace {
    pub who: sack.Id
    /// Where that was.
    pub pos: math.Vec3
    /// The tick it was.
    pub tick: u64
    pub sense: Sense
}

/// Everyone a character remembers, the oldest acquaintance first.
@derive(Eq, sack.Component)
pub struct Memory { pub traces: Vec<Trace> = [] }

/// Remembers where someone was. It replaces what was known, except that a sound does not replace a sight of
/// the same tick.
pub fn Memory.note(mut m: Memory, trace: Trace)

/// Looks at someone. `clear` is whether nothing stands in the way. It answers whether they are seen now.
pub fn Memory.look(mut m: Memory, senses: Senses, eye: math.Vec3, facing: math.Vec3, who: sack.Id, at: math.Vec3, clear: bool, now: u64) -> bool

/// Listens to a sound someone made. It answers whether it was heard.
pub fn Memory.listen(mut m: Memory, senses: Senses, ear: math.Vec3, who: sack.Id, at: math.Vec3, loudness: f32, now: u64) -> bool

/// Drops everything older than the senses remember.
pub fn Memory.fade(mut m: Memory, senses: Senses, now: u64)

/// Forgets someone, for example because they died.
pub fn Memory.forget(mut m: Memory, who: sack.Id)

/// The last that is known about someone.
pub fn Memory.last(m: Memory, who: sack.Id) -> Option<Trace>

/// The newest trace of all. The first of two equals wins.
pub fn Memory.newest(m: Memory) -> Option<Trace>
```

## `sketch.blood`: Pictures for finding mistakes

```blood
/// What a line or a disc of a sketch stands for.
@derive(Copy, Eq, Show)
pub enum Mark {
    /// An edge that two polygons share.
    Edge
    /// The edge of the mesh.
    Wall
    /// A link, from its start to its end.
    Link
    /// The way that is left to a walker.
    Way
    /// Where a walker wants to go.
    Goal
    /// A walker, by what it is doing.
    Body(Travel)
    /// Where a walker will be in half a second.
    Heading
    /// The border of what a character sees.
    View
    /// Something that a character remembers.
    Trace
}

/// A line between two places.
@derive(Copy, Eq)
pub struct Line { pub a: math.Vec3, pub b: math.Vec3, pub mark: Mark }

/// A flat disc on the ground.
@derive(Copy, Eq)
pub struct Disc { pub at: math.Vec3, pub radius: f32, pub mark: Mark }

/// Lines and discs, in the order they are added.
pub struct Sketch {
    pub lines: Vec<Line> = []
    pub discs: Vec<Disc> = []
}

/// What `Part.sketch` shows.
@derive(Copy)
pub struct Shown {
    pub mesh: bool = true
    pub links: bool = true
    pub walkers: bool = true
    pub ways: bool = true
    /// Which kind of body's mesh.
    pub body: u32 = 0
}

/// A picture of the ground and of everybody on it.
///
/// ```blood
/// // In `draw`, over everything else:
/// w.nav.sketch().draw_flat(mut cx.scene, width: 0.05)
/// ```
pub fn Part.sketch(p: Part, shown: Shown = Shown {}) -> Sketch

/// Adds the edges of a mesh. An edge that two polygons share is added once.
pub fn Sketch.add_mesh(mut s: Sketch, m: Mesh)

/// Adds the links that are in use.
pub fn Sketch.add_links(mut s: Sketch, m: Mesh)

/// Adds the way that is left to a walker, and its goal.
pub fn Sketch.add_way(mut s: Sketch, w: Walker)

/// Adds a walker with its velocity.
pub fn Sketch.add_walker(mut s: Sketch, w: Walker)

/// Adds the border of what a character sees from `eye` when it looks along `facing`, stopped by the walls of the mesh.
pub fn Sketch.add_view(mut s: Sketch, senses: Senses, m: Mesh, eye: Spot, facing: math.Vec3)

/// Adds what a character remembers, as lines from where it is.
pub fn Sketch.add_memory(mut s: Sketch, from: math.Vec3, memory: Memory)

/// A colour for a mark. A game can choose its own and read the lines itself.
pub fn Mark.color(m: Mark) -> sack.Color

/// How a sketch is drawn.
@derive(Copy)
pub struct Pen {
    /// How wide a thin line is, in units of the scene. Walls are twice as wide.
    pub width: f32 = 0.05
    /// How many units of the scene one unit of the plan takes.
    pub scale: f32 = 1.0
    /// The layer of the lines. Bodies and goals are drawn one layer above them.
    pub layer: i32 = 100
}

/// Draws the sketch into a 2D scene, seen from above: the plan's `x` is the scene's, and the plan's `z` is its `y`.
pub fn Sketch.draw_flat(s: Sketch, mut scene: sack.Scene, pen: Pen = Pen {})
```

## `problems.blood`: What went wrong, in words

```blood
/// What was wrong with this mesh and with what was asked of it, oldest first, at most 32. A test can say
/// `assert mesh.problems() == []`.
pub fn Mesh.problems(m: Mesh) -> Vec<str>

/// Why a spot cannot be used on this mesh, and what to do. `None` when it can.
///
/// `if mesh.fault(spot) is .Some(why) { .. }`
pub fn Mesh.fault(m: Mesh, s: Spot) -> Option<str>
```
