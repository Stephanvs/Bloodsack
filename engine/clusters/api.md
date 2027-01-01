# API of `clusters`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Virtualized geometry: a mesh as a hierarchy of small clusters, and the choice of which ones to draw. The comment in [`package.blood`](package.blood) says how to begin. These are the 40 types and 85
functions of the package, in the namespace `clusters`.

| File | What it holds |
|---|---|
| `part` | Clustered models in a world |
| `bake` | A packed model as bytes, for a file |
| `build` | The offline builder |
| `levels` | Simpler versions of a whole mesh, for a renderer that draws one of a few for each thing |
| `limits` | The sizes every other file agrees on |
| `loose` | Leaves, grass and rubble: parts that hang on nothing |
| `mesh` | The input: an indexed triangle mesh, and the preparation it needs before it can be clustered |
| `nearest` | The nearest triangle to a point |
| `pack` | The hierarchy as the GPU reads it: plain 32-bit words for storage buffers |
| `partition` | Cuts a graph into parts of limited size with few and light edges between them |
| `select` | Chooses the clusters to draw |
| `shade` | How much a coarser surface changes what light and textures show, as a distance |
| `shape` | Spheres and cones around geometry |
| `simplify` | Removes triangles from a patch of surface by collapsing edges, without touching its border |
| `skin` | Meshes that joints bend |
| `view` | What a camera sees, and whether something is in it |

## `part.blood`: Clustered models in a world

```blood
/// Shows a clustered model. `follow` keeps `at` equal to the entity's `sack.Transform3`, and a game
/// that has no such component sets it by hand.
@derive(Copy, sack.Component)
pub struct Shown {
    /// The number that `Library.add` gave.
    pub model: u32 = 0
    pub at: Placement = Placement {}
}

/// Every model that can be shown. Loading a model adds it once.
pub struct Library {
    pub models: Vec<Hierarchy> = []
}

/// Adds a model and returns its number.
pub fn Library.add(mut l: Library, move h: Hierarchy) -> u32

/// Where the clusters are chosen for.
@derive(Copy, sack.Dump)
pub struct Camera {
    pub eye: math.Vec3 = math.Vec3 { x: 0.0, y: 2.0, z: 5.0 }
    pub target: math.Vec3 = math.Vec3.ZERO
    /// The vertical field of view in degrees.
    pub fov: f32 = 60.0
    pub width: f32 = 1920.0
    pub height: f32 = 1080.0
    pub near: f32 = 0.1
    /// The most pixels that a drawn surface may be off.
    pub threshold: f32 = 0.9
}

/// What the camera sees.
pub fn Camera.view(c: Camera) -> View

/// One cluster to draw, of one entity.
@derive(Copy, sack.Saved)
pub struct Draw { pub entity: sack.Id, pub model: u32, pub cluster: u32 }

/// The clusters to draw this frame. `choose` fills it anew each time.
@derive(sack.Saved)
pub struct Picked {
    pub draws: Vec<Draw> = []
    pub triangles: u64 = 0
}

/// Everything this module stores. A game puts one in its world.
@derive(sack.Part)
pub struct Part {
    pub shown: sack.Store<Shown> = sack.Store.new()
    pub library: Library = Library {}
    pub camera: Camera = Camera {}
    pub picked: Picked = Picked {}
}

/// This module's systems. A game calls one from a hook: `clusters.System_for_choose(mut w.clusters, mut cx)`.
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Part, mut cx: sack.Ctx)
}

/// Chooses the clusters of every shown model for the camera.
pub fn choose(shown: sack.Store<Shown>, library: Library, camera: Camera, mut picked: Picked)

/// Puts every shown model where its entity is. The transforms belong to the world and not to this
/// module, so a game hands them over: `clusters.follow(mut cx, mut w.clusters.shown, w.transform)`.
pub fn follow(mut cx: sack.Ctx, mut shown: sack.Store<Shown>, transform: sack.Store<sack.Transform3>)
```

## `bake.blood`: A packed model as bytes, for a file

```blood
/// Why some bytes are not a packed model.
@derive(Copy, Eq, Show)
pub enum BakeError {
    /// The file is something else.
    NotAModel
    /// Another version of this package wrote it. Bake the mesh again.
    Version { found: u32, wanted: u32 }
    /// The file was cut short or changed.
    Damaged
}

/// The whole message.
pub fn BakeError.text(e: BakeError) -> str

/// Goes up when the layout of this file or of `pack.blood` changes.
pub const BAKE_VERSION: u32 = 3

/// Writes a packed model as bytes. `unbake` reads them.
pub fn Packed.bake(p: Packed) -> Vec<u8>

/// Reads what `Packed.bake` wrote. Bytes from anywhere else are refused and never crash it.
pub fn unbake(bytes: [u8]) -> Packed fails { BakeError }
```

## `build.blood`: The offline builder

```blood
/// A few triangles that are drawn or skipped together.
@derive(Copy)
pub struct Cluster {
    /// Where its vertices are in `Hierarchy.vertices`.
    pub first_vertex: u32
    pub vertex_count: u32
    /// Where its triangles are in `Hierarchy.triangles`.
    pub first_triangle: u32
    pub triangle_count: u32
    /// 0 for the source, and one more for each round of simplification.
    pub level: u32
    /// Around its vertices.
    pub bounds: Sphere
    /// Around its vertices also while they blend into the coarser level. Culling needs this one.
    pub swept: Sphere
    /// Holds the normals while the cluster blends into the coarser level.
    pub cone: Cone
    /// Holds the normals before it starts to. This one is narrower.
    pub still: Cone
    /// The group whose simplification made this cluster. `NONE` at level 0.
    pub made_by: u32
    /// The group that replaces this cluster by coarser ones. `NONE` when nothing coarser exists.
    pub group: u32
}

/// Clusters that are replaced together. The coarser clusters that replace them are the ones whose
/// `made_by` is this group.
@derive(Copy)
pub struct Group {
    /// Everything the group replaces, and the spheres of the groups that made those. Its nearest
    /// point is where the group's error looks largest.
    pub sphere: Sphere
    /// How far the coarser surface is from the source at most, in the mesh's own units. It is larger
    /// than the error of every group that made one of the clusters.
    pub error: f32
    /// The largest error of the groups that made its clusters. 0 when they are the source.
    pub inner: f32
    pub level: u32
    /// The clusters it replaces are `Hierarchy.clusters[first..first + count]`.
    pub first: u32
    pub count: u32
}

/// A mesh at every level of detail.
pub struct Hierarchy {
    /// The vertices of every level. Coarser levels add some only where loose parts grow, see `Loose`.
    pub mesh: Mesh
    /// Clusters that share a `group` are neighbours in this list. The ones without come last.
    pub clusters: Vec<Cluster>
    pub groups: Vec<Group>
    /// The mesh vertices of each cluster.
    pub vertices: Vec<u32>
    /// For each entry of `vertices`, the mesh vertex that it becomes in the coarser level. When all
    /// vertices of a group have moved there, its clusters look exactly like the ones that replace them.
    pub targets: Vec<u32>
    /// One word per triangle, see `Triangle.of_word`.
    pub triangles: Vec<u32>
    /// The search tree over the groups that `select` walks.
    pub tree: Vec<Node>
}

/// A triangle of a cluster: three of the cluster's vertices, and a material.
@derive(Copy, Eq, Show)
pub struct Triangle { pub a: u32, pub b: u32, pub c: u32, pub material: u32 }

/// Packs a triangle in one word. The corners take 7 bits each from the lowest bit up, and the
/// material takes the 11 bits above them.
pub fn Triangle.word(t: Triangle) -> u32

/// Reads a packed triangle.
pub fn Triangle.of_word(w: u32) -> Triangle

/// How to build.
@derive(Copy)
pub struct Options {
    pub care: Care = Care {}
    pub shading: Shading = Shading {}
    /// The least ratio between the error of a group and those of the groups below it. A cluster needs
    /// room to blend into the coarser level before that one replaces it. 1 leaves no room where a
    /// level adds little error, and there the detail changes in jumps.
    pub growth: f32 = 1.25
    /// What happens to leaves, grass and other parts that hang on nothing.
    pub loose: Loose = Loose.Grow
    /// How large a loose part may look when it goes or grows, as a share of the threshold: at 0.5 a
    /// leaf goes when it is two thresholds wide.
    pub loose_size: f32 = 0.5
    /// The most clusters in a group. A larger group has less locked border inside it, and a smaller
    /// one lets the detail change in finer steps. More than 48 would not always fit a page.
    pub group_size: u64 = 20
}

/// Builds the hierarchy of a mesh. Call `prepare` on the mesh first.
pub fn build(move mesh: Mesh, options: Options = Options {}) -> Hierarchy fails { MeshError }

/// Builds as `build` does, asking before each chunk and simplification job whether it should go on. Returns `.None` when stopped.
/// A loading thread uses it so closing a game need not wait for the remaining levels of a large model.
pub fn build_while(move mesh: Mesh, go_on: () -> bool, options: Options = Options {}) -> Option<Hierarchy> fails { MeshError }

/// Does what `build` does on every thread that `std.tasks.Tasks` gives. The result is the same to
/// the last bit, because the groups of a round do not depend on each other.
pub fn build_parallel(move mesh: Mesh, options: Options = Options {}) -> Hierarchy needs { std.tasks.Tasks } fails { MeshError }

/// The triangles of a cluster as mesh vertices, three per triangle.
pub fn Hierarchy.corners(h: Hierarchy, cluster: u32, mut out: Vec<u32>)

/// How far a cluster is from the source at most.
pub fn Hierarchy.error_of(h: Hierarchy, cluster: u32) -> f32
```

## `levels.blood`: Simpler versions of a whole mesh, for a renderer that draws one of a few for each thing

```blood
/// How to make levels.
@derive(Copy)
pub struct LevelOptions {
    /// Each level has this share of the triangles of the one before.
    pub share: f32 = 0.4
    /// No level has fewer triangles than this.
    pub least: u64 = 48
    pub most: u32 = 6
    pub care: Care = Care { normal: 1.0, cross: true }
}

/// A simpler version of a mesh.
pub struct Level {
    /// Three vertices of the mesh for each triangle.
    pub indices: Vec<u32>
    /// One for each triangle.
    pub materials: Vec<u32>
    pub off: Off
}

/// How far a level is from the mesh, in three ways, each as a length in the units of the mesh. `compare.blood` says how they are measured.
@derive(Copy, Eq, Show)
pub struct Off {
    /// The farthest that a point of a piece is from the same piece on the other side, in all poses of the mesh. A piece that is gone
    /// counts with its width.
    pub moved: f32 = 0.0
    /// How far the picture slides over the surface, wherever somebody could see it.
    pub slid: f32 = 0.0
    /// How large a place is that is shaded in another way, times how much. Or how large one is that covers less in all, or has another
    /// colour in the mean.
    pub shaded: f32 = 0.0
}

/// The largest of the three.
pub fn Level.error(l: Level) -> f32

/// The levels of the mesh, the finest first. Empty when hardly any triangle can go, as in a crate of twelve or in a model
/// whose every triangle is shaded by itself. Vertices that are equal must be one: `assets.Surface.welded` joins them.
///
/// `paint` gives the colour of a material at a place of its picture, from 0 to 1 and as the eye sees it. Then a picture may slide
/// where that changes no colour, as in a palette of flat ones. `.None` stands for a material whose picture may not slide at all,
/// such as one with bumps.
///
/// `go_on` is asked every few milliseconds. When it says no, there are no levels. A million triangles take some seconds.
pub fn Mesh.levels(m: Mesh, how: LevelOptions, paint: (u32, math.Vec2) -> Option<math.Vec3>, go_on: () -> bool) -> Vec<Level>
```

## `limits.blood`: The sizes every other file agrees on

```blood
/// The most triangles in a cluster.
pub const MAX_TRIANGLES: u64 = 128

/// The most vertices in a cluster.
///
/// A connected patch without holes that has T triangles and B border edges has (T + B + 2) / 2
/// vertices. A full cluster passes 128 vertices only when more than 126 of its edges are border,
/// and a compact one has about 32. So the triangle limit is the one that binds, and a smaller
/// vertex limit would cost fill at texture seams. 128 also keeps a corner in 7 bits, which leaves
/// 11 bits for the material in one 32-bit word per triangle, and it is inside the output limits
/// that mesh shaders have, should the engine use them later.
pub const MAX_VERTICES: u64 = 128

/// The most materials in a mesh. The material shares a word with the three corners.
pub const MAX_MATERIALS: u32 = 2048
```

## `loose.blood`: Leaves, grass and rubble: parts that hang on nothing

```blood
/// What becomes of loose parts in coarser levels.
@derive(Copy, Eq, Show)
pub enum Loose {
    /// All stay. A far tree is then as heavy as a near one.
    Keep
    /// Some go. Far trees get bare.
    Drop
    /// Some go, picked at random, and the others grow.
    GrowRandom
    /// Some go, evenly picked, and the others grow.
    Grow
}
```

## `mesh.blood`: The input: an indexed triangle mesh, and the preparation it needs before it can be clustered

```blood
/// An index that points at nothing.
pub const NONE: u32 = 0xFFFF_FFFF

/// A triangle mesh. Triangles are counterclockwise seen from outside.
pub struct Mesh {
    pub positions: Vec<math.Vec3> = []
    /// One unit normal per position.
    pub normals: Vec<math.Vec3> = []
    /// One texture coordinate per position.
    pub uvs: Vec<math.Vec2> = []
    /// Three vertices per triangle.
    pub indices: Vec<u32> = []
    /// One material per triangle, below 2048.
    pub materials: Vec<u32> = []
    /// For a mesh that bends, four joints per vertex in one word, the first in the lowest byte. Empty
    /// for others. `Mesh.bind` fills it.
    pub joints: Vec<u32> = []
    /// What each of the four joints counts, in parts of 255 that add up to 255.
    pub weights: Vec<u32> = []
    /// For `levels`: where the vertices of a mesh that bends are in some other poses. A level must fit there too, or an elbow
    /// that looks right while it is straight has a dent when it bends.
    pub poses: Vec<Vec<math.Vec3>> = []
}

/// How many triangles the mesh has.
pub fn Mesh.triangle_count(m: Mesh) -> u64

/// Adds a vertex and returns its index.
pub fn Mesh.vertex(mut m: Mesh, position: math.Vec3, normal: math.Vec3, uv: math.Vec2) -> u32

/// Adds a triangle.
pub fn Mesh.triangle(mut m: Mesh, a: u32, b: u32, c: u32, material: u32)

/// The box around every vertex.
pub fn Mesh.bounds(m: Mesh) -> math.Aabb

/// What makes a mesh unusable for `build`.
@derive(Copy, Eq, Show)
pub enum MeshError {
    /// The vertex lists differ in length, or the triangle lists do not match.
    Lengths
    /// An index points past the last vertex.
    Index { corner: u64 }
    /// A position, a normal or a texture coordinate is not finite.
    NotFinite { vertex: u64 }
    /// Some vertices have joints and others have none, or the weights of a vertex do not add up.
    Joints { vertex: u64 }
    /// A material does not fit the packed triangle word.
    Material { triangle: u64 }
}

/// The whole message.
pub fn MeshError.text(e: MeshError) -> str

/// Refuses a mesh that the builder cannot read.
pub fn Mesh.check(m: Mesh) fails { MeshError }

/// For each vertex, the first vertex at the same position. Two vertices that differ only in normal
/// or texture coordinate share a position id, so an edge along a seam is still one edge.
pub fn position_ids(positions: Vec<math.Vec3>) -> Vec<u32>

/// The same, and places on a rim count as one when they are closer than a millionth of the mesh's size. The pole of a ball is often a
/// ring of vertices a few rounding errors wide. To a simplifier that is a hole, and it would open it. Closed things that touch
/// have no rim there, so they stay apart.
pub fn near_ids(m: Mesh) -> Vec<u32>

/// Merges vertices that are equal in every attribute, and drops triangles without area in the
/// index list, which are those with two corners at one position.
pub fn weld(m: Mesh) -> Mesh

/// For each of `n` vertices, the corners that use it. `corners[first[v]..first[v + 1]]` are indices
/// into the index list.
pub struct Corners {
    pub first: Vec<u32>
    pub corners: Vec<u32>
}

/// Lists the corners around each vertex.
pub fn Corners.of(indices: Vec<u32>, n: u64) -> Corners

/// Orders triangles so that a vertex cache of `size` entries is hit often, after Sander, Nehab and
/// Barczak (2007). Returns the triangles in their new order.
pub fn cache_order(indices: Vec<u32>, n: u64, size: u32) -> Vec<u32>

/// How many vertices a first-in first-out cache of `size` entries has to transform per triangle.
/// 0.5 is the limit for a large mesh, and 3.0 means the cache never helps.
pub fn cache_misses(indices: Vec<u32>, n: u64, size: u32) -> f32

/// Everything `build` wants done first: welds, orders triangles for the vertex cache, and numbers
/// vertices in the order the triangles fetch them, which also drops unused ones.
pub fn prepare(m: Mesh) -> Mesh
```

## `nearest.blood`: The nearest triangle to a point

```blood
/// Triangles sorted along a space-filling curve, under a tree of boxes with `FAN` children each. A
/// search looks at `FAN` boxes or triangles at once.
pub struct Nearest {
    // private state
}

/// What a search found.
@derive(Copy)
pub struct Hit {
    /// The number the caller gave the triangle, or `NONE` in an empty tree.
    pub triangle: u32
    /// The square of the distance to it.
    pub distance_sq: f32
    /// Where the triangle is in the tree. Passed back as a hint, it makes a search nearby faster.
    pub slot: u32
}

/// Builds a tree over the triangles `corner[3 * i..3 * i + 3]`, which index `at`.
pub fn Nearest.new(corner: Vec<u32>, at: Vec<math.Vec3>) -> Nearest

/// The square of the distance from `p` to the triangle `a`, `b`, `c`. The seven cases are the
/// inside, the three edges and the three corners (Ericson, "Real-time collision detection", 2005).
pub fn point_triangle_sq(p: math.Vec3, a: math.Vec3, b: math.Vec3, c: math.Vec3) -> f32

/// The three corners of a triangle, by the caller's number.
pub fn Nearest.triangle(t: Nearest, name: u32) -> (math.Vec3, math.Vec3, math.Vec3)

/// The triangle nearest to `p`. `hint` is the `slot` of an earlier hit near `p`, or `NONE`.
pub fn Nearest.find(t: Nearest, p: math.Vec3, hint: u32) -> Hit

/// The nearest of those triangles that `fits` says yes to. `fits` gets the caller's number of a triangle, and is asked about those that
/// are nearer than the best so far. None that is as far as `most` or farther counts.
pub fn Nearest.find_where(t: Nearest, p: math.Vec3, hint: u32, fits: u32 -> bool, most: f32 = std.f32.INFINITY) -> Hit

/// The smallest sum of the way to a triangle and what `cost` says of it, when that is below `most`, and else `most`. The way goes over
/// the surface: `height` is how far `p` is from it, and does not count. A triangle that is too far to matter is not asked about.
pub fn Nearest.cheapest(t: Nearest, p: math.Vec3, height: f32, most: f32, cost: u32 -> f32) -> f32

/// The caller's numbers of all triangles that are no farther than `reach` from `p`, in no order.
pub fn Nearest.within(t: Nearest, p: math.Vec3, reach: f32, mut out: Vec<u32>)
```

## `pack.blood`: The hierarchy as the GPU reads it: plain 32-bit words for storage buffers

```blood
pub const RECORD_BYTES: u64 = 64
pub const NODE_BYTES: u64 = 48

/// How many times over the threshold the error of the coarser level still is when a cluster starts
/// to blend into it. A cluster has the largest of these that is below the ratio of that error to the
/// one before it, so a cluster never appears half blended.
pub const BLEND_STARTS: [f32; 8] = [1.0, 1.04, 1.1, 1.2, 1.3, 1.4, 1.5, 2.0]

/// Whether the error of the coarser level is so near the threshold that a cluster blends. `code` is
/// the cluster's place in `BLEND_STARTS`. It multiplies and compares only, so a shader agrees to the
/// last bit.
pub fn View.is_blending(v: View, s: Sphere, error: f32, code: u32) -> bool
pub const PAGE_BYTES: u64 = 131072

/// A hierarchy in storage buffers.
pub struct Packed {
    pub records: Vec<u32>
    pub nodes: Vec<u32>
    pub pages: Vec<u32>
    /// The distance between two values of a position. It is a power of two. A position moves by half
    /// of it at most along each axis.
    pub position_step: f32
    /// For each cluster, the page with the finer clusters it was made from, or `NONE` at level 0.
    pub finer: Vec<u32>
    /// For each cluster, the cone that holds until it starts to blend, packed like the one in its record.
    pub still: Vec<u32>
    /// For each cluster of a mesh that bends, up to `MAX_LIMBS` joints in two words, a byte each, and
    /// `NO_JOINT` for none. Two full words mean that it has more. Empty for other meshes.
    pub limbs: Vec<u32>
    /// For each joint, a sphere around the vertices that it moves, at rest. The radius is below 0 when
    /// it moves none. Empty for meshes that do not bend.
    pub joints: Vec<Sphere>
    /// For each page, the pages that must be loaded before it. The first page needs none.
    pub needs: Vec<Vec<u32>>
}

/// What cannot be packed.
@derive(Copy, Eq, Show)
pub enum PackError {
    /// The mesh is so large for its position step that a cluster needs more than 21 bits per axis.
    TooFine { cluster: u64 }
}

/// The whole message.
pub fn PackError.text(e: PackError) -> str

/// How many pages there are.
pub fn Packed.page_count(p: Packed) -> u64

/// Packs a hierarchy. `precision` is the largest step between two positions that is acceptable. With
/// 0 the step is about a 65536th of the mesh's longest side. The errors in the records do not count
/// the rounding of positions, which is at most 0.87 steps.
pub fn pack(h: Hierarchy, precision: f32 = 0.0) -> Packed fails { PackError }

/// Packs a direction in two numbers of `bits` bits each. Of the four nearest codes it takes the best.
pub fn pack_direction(n: math.Vec3, bits: u32) -> u32

/// Reads a direction that `pack_direction` packed.
pub fn unpack_direction(code: u32, bits: u32) -> math.Vec3

/// Packs a cone in 24 bits. The packed cone holds the original one.
pub fn pack_cone(c: Cone) -> u32

/// Reads a packed cone.
pub fn unpack_cone(code: u32) -> Cone

/// A corner of a triangle as the vertex shader sees it.
@derive(Copy)
pub struct Corner {
    pub position: math.Vec3
    pub normal: math.Vec3
    pub uv: math.Vec2
    pub material: u32
    /// See `Mesh.joints`. 0 in a mesh that does not bend.
    pub joints: u32 = 0
    pub weights: u32 = 0
}

/// Where the words of a cluster start in `pages`.
pub fn Packed.start(p: Packed, cluster: u64) -> u64

/// The numbers of triangles and vertices in a cluster. A draw has three vertices per triangle.
pub fn Packed.sizes(p: Packed, cluster: u64) -> (u64, u64)

/// What a vertex shader does for vertex `index` of a draw of `cluster`. It reads words and does
/// nothing that a shader cannot. `blend` runs from 0 for the cluster itself to 255 for the coarser
/// level that replaces it, see `Packed.blend`.
pub fn Packed.pull(p: Packed, cluster: u64, index: u64, blend: u32 = 0) -> Corner

/// `pull` for a mesh that bends, in a pose. A blending vertex goes from where the pose takes it to
/// where the pose takes the vertex that it becomes, so the coarser level fits in every pose.
pub fn Packed.pull_posed(p: Packed, cluster: u64, index: u64, blend: u32, joints: [Joint]) -> Corner

/// How far a cluster of the cut has blended into the coarser level, from 0 to 255. It is 255 when
/// that level is about to replace it. All clusters of a group ask with the same numbers.
pub fn Packed.blend(p: Packed, v: View, cluster: u64) -> u32

/// Reads a node of the search tree.
pub fn Packed.node(p: Packed, i: u64) -> Node

/// Whether a cluster is in the cut, from its record alone. With every page loaded this agrees with
/// `Hierarchy.in_cut` on every cluster.
///
/// `loaded` says which pages are in memory. Where the wanted clusters are not, the coarser ones that
/// replace them are in the cut instead. For that to cover the surface, a page may only be loaded
/// after the pages it `needs`, and the first page must always be.
pub fn Packed.in_cut(p: Packed, v: View, cluster: u64, loaded: Vec<bool>) -> bool

/// Whether a cluster of the cut can be seen, from its record alone.
pub fn Packed.is_visible(p: Packed, v: View, cluster: u64) -> bool
```

## `partition.blood`: Cuts a graph into parts of limited size with few and light edges between them

```blood
/// An undirected graph with weighted edges and a place in space for every node. Each edge is listed
/// from both ends: `to[first[v]..first[v + 1]]` are the neighbours of `v`.
pub struct Graph {
    pub first: Vec<u32>
    pub to: Vec<u32>
    pub weight: Vec<i32>
    pub at: Vec<math.Vec3>
}

/// The parts of a graph. Part `i` holds the nodes `order[starts[i]..starts[i + 1]]`.
pub struct Parts {
    pub order: Vec<u32>
    pub starts: Vec<u32>
}

/// How many parts there are.
pub fn Parts.len(p: Parts) -> u64

/// The nodes of part `i`.
pub fn Parts.nodes(p: Parts, i: u64) -> [u32]

/// Cuts `g` into parts of at most `most` nodes. `spare` is the share of each part that may stay
/// empty, which is the room the border has to become smooth.
pub fn partition(g: Graph, most: u64, spare: f32) -> Parts

/// The graph of a triangle list. Two triangles are neighbours when they share an edge. `corner`
/// holds a mesh vertex per corner, `points` a position id below `n` per corner, and `at` the
/// position of each mesh vertex.
pub fn triangle_graph(corner: Vec<u32>, material: Vec<u32>, points: Vec<u32>, n: u64, at: Vec<math.Vec3>) -> Graph

/// Cuts a triangle list into parts that fit a cluster: at most `MAX_TRIANGLES` triangles and at
/// most `MAX_VERTICES` vertices.
pub fn cluster_parts(corner: Vec<u32>, g: Graph) -> Parts
```

## `select.blood`: Chooses the clusters to draw

```blood
/// A node of the search tree. Its children, or its clusters, can only be needed when it is near.
@derive(Copy)
pub struct Node {
    /// Around the spheres of the groups below it.
    pub sphere: Sphere
    /// The largest error of the groups below it.
    pub error: f32
    /// Around the clusters below it.
    pub bounds: Sphere
    /// `Hierarchy.clusters[first..first + count]` in a leaf, and `Hierarchy.tree` in other nodes.
    pub first: u32
    pub count: u32
    pub leaf: bool
}

/// The most children of a node.
pub const TREE_FAN: u64 = 8

/// Whether a cluster belongs to the cut, from its own numbers alone.
pub fn Hierarchy.in_cut(h: Hierarchy, v: View, c: Cluster) -> bool

/// Every cluster of the cut, also those the camera cannot see. This asks each cluster in turn.
pub fn Hierarchy.cut(h: Hierarchy, v: View) -> Vec<u32>

/// How much work a selection was, and what it left out.
@derive(Copy)
pub struct Tally {
    pub nodes: u64 = 0
    pub clusters: u64 = 0
    /// Clusters of the cut that are outside the picture, turned away, or hidden.
    pub outside: u64 = 0
    pub turned: u64 = 0
    pub hidden: u64 = 0
}

/// Adds the clusters to draw to `out`: those in the cut that the view may see. `depth` is what was
/// drawn before, if there is any.
pub fn Hierarchy.select(h: Hierarchy, v: View, depth: Option<DepthPyramid>, mut out: Vec<u32>) -> Tally
```

## `shade.blood`: How much a coarser surface changes what light and textures show, as a distance

```blood
/// What the error of a coarser level counts beside the distance between the surfaces.
@derive(Copy)
pub struct Shading {
    /// The most that the mean normal of a box of 4 by 4 pixels may change, as a length between unit
    /// vectors. 0 does not count normals.
    pub normal: f32 = 0.2
    /// How many pixels a texture may slide over the surface. 0 does not count textures.
    pub slide: f32 = 2.0
    /// For a mesh that bends: how far two joints carry a point apart, as a share of the mesh's size. A
    /// coarser level that mixes joints in another way is off by its share of that. A pose that bends
    /// more than usual needs more.
    pub bend: f32 = 0.05
}
```

## `shape.blood`: Spheres and cones around geometry

```blood
/// A ball around something.
@derive(Copy, Eq)
pub struct Sphere {
    pub center: math.Vec3 = math.Vec3.ZERO
    pub radius: f32 = 0.0
}

/// A small sphere around all the given ones. It is not the smallest, but it is close: the centre
/// walks toward the farthest sphere in ever shorter steps (Badoiu and Clarkson, 2003).
pub fn Sphere.around(inner: Vec<Sphere>) -> Sphere

/// The directions a cluster faces. Every triangle's normal is within the cone.
@derive(Copy, Eq)
pub struct Cone {
    pub axis: math.Vec3 = math.Vec3.Z
    /// The sine of the angle between the axis and the normal farthest from it. 1 means that the
    /// cluster faces too many ways to be culled.
    pub cutoff: f32 = 1.0
}

/// The cone around the normals of the given triangles, three positions each.
pub fn Cone.around(corners: Vec<math.Vec3>) -> Cone

/// The cone around the normals of triangles while their corners slide in straight lines from one
/// place to another, three corners each. A normal is a quadratic curve in how far they have slid, so
/// it stays between the three control points of that curve (Bezier).
pub fn Cone.around_slide(from_: Vec<math.Vec3>, to: Vec<math.Vec3>) -> Cone
```

## `simplify.blood`: Removes triangles from a patch of surface by collapsing edges, without touching its border

```blood
/// What the order of collapses weighs, beside the distance to the surface.
@derive(Copy)
pub struct Care {
    /// How far a surface may move to avoid a change of one radian in its normal, as a share of the
    /// patch's mean edge.
    pub normal: f32 = 0.25
    /// The price of a texture that slides over the surface by some distance, relative to a surface
    /// that moves by that distance.
    pub uv: f32 = 0.25
    /// The price of a border, a seam or a material line that moves, relative to a surface that does.
    pub line: f32 = 4.0
    /// The price of a vertex that moves onto one with other joints, as a share of the patch's mean
    /// edge. Such a collapse looks right at rest and tears when the mesh bends.
    pub joint: f32 = 0.5
    /// Lets a vertex cross a hard edge or a seam of the texture, and pays for what then looks different. Without it whatever
    /// lies on more than one such line stays, and that is every corner of a crate. Small parts that hang on nothing, such as
    /// nails, may go as a whole. Not for patches of one surface: their neighbours could not do the same.
    pub cross: bool = false
}

/// A piece of surface with its own vertex numbers.
pub struct Patch {
    /// The mesh vertex behind each of the patch's vertices.
    pub vertices: Vec<u32> = []
    /// For each vertex, the patch's number for its position.
    pub point: Vec<u32> = []
    /// The mesh's position id of each point.
    pub places: Vec<u32> = []
    /// Whether another patch uses the point too.
    pub shared: Vec<bool> = []
    /// Points that `simplify` leaves alone although no other patch uses them. Empty for none.
    pub held: Vec<bool> = []
    /// Three vertices per triangle.
    pub corners: Vec<u32> = []
    pub materials: Vec<u32> = []
    /// For each triangle, whether `simplify` moved one of its corners.
    pub moved: Vec<bool> = []
    /// The points that `simplify` removed.
    pub removed: Vec<u32> = []
    /// For each vertex, the one that `simplify` moved it onto in the end, or itself. When all
    /// vertices are at those places, the old triangles form exactly the new surface.
    pub became: Vec<u32> = []
}

/// Collects triangles into a patch. `corners` are mesh vertices, `place` has the position id of
/// each mesh vertex, and `owner[id]` is `me` when no other patch uses that position.
pub fn Patch.new(corners: Vec<u32>, materials: Vec<u32>, place: Vec<u32>, owner: Vec<u32>, me: u32) -> Patch

/// Collapses edges of the patch, cheapest first, until at most `goal` triangles are left or no
/// collapse is allowed. The patch keeps its vertex numbers and loses triangles.
pub fn simplify(mut p: Patch, m: Mesh, goal: u64, care: Care)
```

## `skin.blood`: Meshes that joints bend

```blood
/// What one joint does to a vertex: the three rows of a matrix. `x.w`, `y.w` and `z.w` move it. It
/// takes a point of the mesh at rest to where the pose puts it.
@derive(Copy, Eq)
pub struct Joint {
    pub x: math.Vec4 = math.Vec4 { x: 1.0, y: 0.0, z: 0.0, w: 0.0 }
    pub y: math.Vec4 = math.Vec4 { x: 0.0, y: 1.0, z: 0.0, w: 0.0 }
    pub z: math.Vec4 = math.Vec4 { x: 0.0, y: 0.0, z: 1.0, w: 0.0 }
}

/// Where the joint takes a point.
pub fn Joint.point(j: Joint, p: math.Vec3) -> math.Vec3

/// What the joint makes of a direction. The result is not of length one when the joint scales.
pub fn Joint.direction(j: Joint, v: math.Vec3) -> math.Vec3

/// A bound on how much any of the joints makes a length longer. 1 when they only turn and move.
pub fn stretch_of(joints: [Joint]) -> f32

/// No joint. A mesh can have 255 of them.
pub const NO_JOINT: u32 = 255

/// The most joints of one cluster that its bounds follow. A cluster with more takes the bounds of the
/// whole mesh.
pub const MAX_LIMBS: u64 = 8

/// Binds a vertex to up to four joints. The weights need not add up to one. Bind every vertex of a
/// mesh or none.
pub fn Mesh.bind(mut m: Mesh, vertex: u32, joints: [u32; 4], weights: [f32; 4])

/// Where a pose takes a vertex.
pub fn bend(joints: [Joint], names: u32, weights: u32, p: math.Vec3) -> math.Vec3

/// What a pose makes of a normal.
pub fn bend_direction(joints: [Joint], names: u32, weights: u32, n: math.Vec3) -> math.Vec3

/// The ball around a whole mesh in a pose. `spheres` has what each joint moves, at rest, as
/// `Packed.joints` lists it.
pub fn posed_ball(joints: [Joint], spheres: [Sphere], stretch: f32) -> Sphere

/// The ball around a cluster in a pose. `limbs` are its two words of `Packed.limbs`, `rest` is its
/// sphere at rest, and `whole` stands in when it has too many joints.
pub fn limb_ball(joints: [Joint], limbs: [u32; 2], rest: Sphere, whole: Sphere, stretch: f32) -> Sphere
```

## `view.blood`: What a camera sees, and whether something is in it

```blood
/// A camera, and how much error it accepts. A perspective camera sees a pyramid. The camera of a sun
/// is `parallel` and sees a box.
@derive(Copy)
pub struct View {
    pub eye: math.Vec3
    pub right: math.Vec3
    pub up: math.Vec3
    pub forward: math.Vec3
    /// The tangent of half the horizontal and of half the vertical field of view. 0 when `parallel`.
    pub slope_x: f32
    pub slope_y: f32
    /// Nothing nearer than this is drawn.
    pub near: f32
    /// How many pixels one unit covers at distance one, in the middle of the picture.
    pub scale: f32
    /// The most pixels that a drawn surface may be off.
    pub threshold: f32 = 1.0
    /// The least distance that an error is looked at from. It is `near`, or 1 when `parallel`.
    pub floor: f32
    /// Half the width and half the height of the box a `parallel` view sees. Else 0.
    pub extent_x: f32 = 0.0
    pub extent_y: f32 = 0.0
    /// Things look equally large at every distance.
    pub parallel: bool = false
    /// A cluster begins to blend into the coarser level when the error of that level is this many
    /// times the threshold. 1 turns blending off, and the detail then changes in jumps.
    pub blend: f32 = 1.5
    /// Seen from inside a stretched copy: what each axis of the mesh is multiplied by, 1 at most, and
    /// one over it. The tests multiply spheres with it.
    pub stretch: math.Vec3 = math.Vec3.ONE
    pub unstretch: math.Vec3 = math.Vec3.ONE
}

/// The picture a view is for.
@derive(Copy)
pub struct Lens {
    /// The vertical field of view in degrees.
    pub fov: f32 = 60.0
    pub width: f32 = 1920.0
    pub height: f32 = 1080.0
    pub near: f32 = 0.1
    /// The most pixels that a drawn surface may be off. A little below one, no change of detail shows.
    pub threshold: f32 = 0.9
}

/// A camera at `eye` that looks at `target`, with `Y` up. Straight up or down, `Z` takes its place.
pub fn View.looking(eye: math.Vec3, target: math.Vec3, lens: Lens = Lens {}) -> View

/// The box a parallel view sees, and the picture it is for.
@derive(Copy)
pub struct Slab {
    /// Half the width and half the height of the box, in units.
    pub half_width: f32 = 10.0
    pub half_height: f32 = 10.0
    /// Pixels, or texels of a shadow map, from top to bottom.
    pub height: f32 = 2048.0
    /// Where the box begins, along the view from the eye. A shadow view keeps the default, because
    /// what is behind its eye still casts a shadow.
    pub near: f32 = -1.0e30
    /// The most pixels that a drawn surface may be off.
    pub threshold: f32 = 1.0
}

/// A view along `toward` in which things look equally large at every distance. The sun sees a scene
/// this way, so its shadow map needs one.
pub fn View.parallel_to(eye: math.Vec3, toward: math.Vec3, slab: Slab = Slab {}) -> View

/// Where a copy of a mesh stands, and how large it is.
@derive(Copy, sack.Dump)
pub struct Placement {
    pub pos: math.Vec3 = math.Vec3.ZERO
    pub rotation: math.Quat = math.Quat.IDENTITY
    pub scale: f32 = 1.0
    /// Makes the copy longer or shorter along each axis of the mesh. A stretched copy gets the detail
    /// that its longest axis needs.
    pub stretch: math.Vec3 = math.Vec3.ONE
}

/// The same place with a `stretch` whose largest part is 1. A sphere then stays large enough, and an
/// error counts at least as much as it should.
pub fn Placement.even(at: Placement) -> Placement

/// The axes of a placed mesh in the world, each of length one. `Placement.scale` is apart.
pub fn Placement.axes(at: Placement) -> [math.Vec3; 3]

/// The same view in the space of a placed mesh. The mesh then needs no transform to be tested, and
/// pixels stay pixels, because the error and the distance scale alike.
pub fn View.from_inside(v: View, place: Placement) -> View

/// How many pixels an error covers when it sits at the nearest point of a sphere.
///
/// The distance is from the eye and not along the view direction. So the detail does not change when
/// the camera turns. Pixels are those in the middle of the picture. Toward a corner a pixel covers
/// less angle, and at 60 degrees and 16:9 the same error covers up to 2.4 times as many.
pub fn View.pixels_of(v: View, s: Sphere, error: f32) -> f32

/// Whether an error at the nearest point of a sphere stays within the threshold. It asks whether
/// `pixels_of` is at most `threshold`, without its square root and its division.
pub fn View.fits(v: View, s: Sphere, error: f32) -> bool

/// Whether a group's coarser clusters are good enough for this view. Every cluster asks this of the
/// group that made it and of the group that replaces it, with the same numbers, so all clusters of a
/// group agree without talking to each other.
pub fn View.accepts(v: View, g: Group) -> bool

/// Whether any of a sphere can be inside the picture. It may say yes for a sphere just outside a corner.
pub fn View.frames(v: View, s: Sphere) -> bool

/// Whether every triangle of a cluster shows its back. `cone` holds the normals and `bounds` the
/// vertices.
pub fn View.behind(v: View, bounds: Sphere, cone: Cone) -> bool

/// The farthest depth in every square of the picture, at every size of square that is a power of
/// two. Depth is reversed: 1 at the near plane, `near / z` beyond it, and 0 at infinity. So the
/// farthest depth is the smallest number.
pub struct DepthPyramid {
    pub width: u32
    pub height: u32
    /// Where each level starts in `texels`, full size first. Each level is half the one before,
    /// rounded up.
    pub levels: Vec<u32>
    pub texels: Vec<f32>
}

/// Builds the pyramid over a depth buffer, row by row from the top.
pub fn DepthPyramid.new(depth: Vec<f32>, width: u32, height: u32) -> DepthPyramid requires depth.len() == width.to_u64() * height.to_u64() && width > 0 && height > 0

/// Whether what the pyramid holds covers a sphere completely. The outline of the sphere is exact
/// (Mara and McGuire, "2D polyhedral bounds of a clipped, perspective-projected 3D sphere", 2013).
/// A `parallel` view has no answer, so nothing is hidden in one.
pub fn DepthPyramid.hides(p: DepthPyramid, v: View, s: Sphere) -> bool
```
