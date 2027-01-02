# API of `assets`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Loading files into typed assets. The comment in [`package.blood`](package.blood) says how to begin. These are the 83 types and 155
functions of the package, in the namespace `assets`.

| File | What it holds |
|---|---|
| `store` | The store: handles, loading, changes, memory |
| `asset` | The kinds of asset |
| `types` | Models, pictures, sounds and sheets as plain data |
| `material` | Materials, lists, text and bytes, and the kind of a file |
| `detail` | Joined vertices, a new order, and simpler versions of a shape |
| `small` | Vertices in less than half the memory |
| `shading` | Normals and tangents that a file leaves out |
| `upload` | Pieces for the graphics card |
| `bake` | Baked files |
| `manifest` | What a finished game holds, and what must be baked again |
| `atlas` | Many pictures in one |
| `texture` | Reading pictures, and packing them in blocks |
| `gltf` | Reading glTF |
| `gltf_schema` | Where a slot of a material reads its picture |
| `sound` | Reading sounds |
| `sheet` | Reading sheets |
| `loader` | Loading one file in steps |
| `check` | What a model promises |
| `error` | Errors |
| `writer` | Writing small glTF files, for tests |
| `ground_canonical` | Durable page cores |
| `ground_page` | Read-only ground pages |
| `ground_revision` | Incremental wire-page edits |
| `link` | How assets hang together: what a loaded one needs, and what changes with it |
| `load` | The way of one asset from a wish to a value: its files are asked for, compared, read and decoded |
| `plan` | What a store plans for the graphics card, and what a renderer really takes from it |
| `room` | The room under `Assets.limit`: who gets it, and who makes way |
| `solid` | A loaded model as plain triangles, for whatever has to know where it is solid |

## `store.blood`: The store: handles, loading, changes, memory

```blood
/// Names one asset of type `T` in the store that gave it out. It is a small value to copy around, and it
/// stays right when the asset is evicted or loaded again.
///
/// Every other store refuses it: reading finds nothing, and a call that would change something is noted
/// in `Assets.problems`. Two stores that were asked for the same things in the same order since they were
/// made are copies of each other, and there a handle means the same in both. Give stores that live side
/// by side names, as in `Assets.named("menu")`, and they are never copies.
@derive(Copy)
pub struct Handle<T> {
    // private state
}

/// Where an asset is on its way.
@derive(Eq, Show)
pub enum State {
    /// A file is still to come or to be decoded, its own or that of an asset it needs.
    Waiting
    /// Loaded, with everything it needs.
    Ready
    /// Its file cannot be used, or does not fit under `Assets.limit`. `why` says what to fix. `reload` tries again, and one
    /// that did not fit comes by itself when the limit is raised.
    Failed { why: str }
    /// Dropped to save memory. `touch` or `load` brings it back.
    Evicted
}

/// A file the store asks for. Read `baked` when it exists, else `path`, and hand the bytes to
/// `supply`. `baked` is empty for a file that has no baked form.
pub struct Want {
    pub path: str
    pub baked: str
    // private state
}

/// What went wrong, and what to do about it.
@derive(Eq, Show, sack.Saved)
pub struct Problem {
    /// The asset's path, or the name of the call that was refused.
    pub path: str
    pub why: str
}

/// Every asset of a game. It is a resource: put `pub assets: assets.Assets = assets.Assets.new()` in
/// the world.
///
/// A snapshot has the list of assets and how far each was, and not what is in them. When a run goes on, its
/// handles are right, and what this store has loaded already stays. The rest is read again: what had been
/// loaded then and is not here, and what was on its way.
@derive(sack.Saved)
pub struct Assets {
    /// Uses a baked file without comparing it with its source. Set it in a game that is released. Without
    /// it the store reads the source of every baked file once, takes its hash, and loads the source when
    /// it is newer. Where there is no source, as in a player's copy, the baked file is used as it is.
    @sack.Saved(skip: "a setting of the store that runs")
    pub trust_baked: bool = false
    /// Looks for files that changed while the game runs, and loads them again. For development. A program that was started
    /// with `--watch` does so with every store, and needs no `watch`.
    ///
    /// `exchange` asks for the checksums of the files behind the loaded assets in turn, two in each step. So a folder of 100
    /// files is looked through in a second. A file that somebody is still writing is left alone until it holds the same for
    /// some steps, because half a text is a text too. When one changes again soon after that, `problems` says so for a while.
    /// It looks at the sources, and not at baked files. After a bake call `reload` or start the game again.
    ///
    /// A run in which a file was loaded again cannot be played back, because no folder has both forms of it.
    @sack.Saved(skip: "a setting of the store that runs")
    pub watch: bool = false
    /// The most memory the assets may take, in bytes, with the files that are being read. 0 is no limit.
    ///
    /// What `touch` named in the last `in_flight` frames is in use, and so is what that needs. It stays, and what is
    /// in use and not here yet comes first. To make room for it the store drops anything else, what was not used for
    /// longest first. What was only loaded ahead takes free room, and that of assets which were used before it was
    /// asked for. So with a limit, touch in each step what the game shows, also while it is still on its way.
    ///
    /// One that does not fit never holds up one that does. An asset that takes more than the whole limit is `Failed`
    /// for as long as that is so, and `problems` names it. It also names what is in use and finds no room.
    @sack.Saved(skip: "a setting of the store that runs")
    pub limit: u64 = 0
    /// How many frames the graphics card may be behind. What a frame used stays until it is done with it.
    @sack.Saved(skip: "a setting of the store that runs")
    pub in_flight: u64 = 3
    /// Hands packed pictures over in blocks, as the graphics card takes them. `format` of the texture then says
    /// which kind. Without it the store unpacks them to plain pixels, so that code which knows nothing of
    /// blocks goes on working. Set it before the first `load`.
    @sack.Saved(skip: "a setting of the store that runs")
    pub blocks: bool = false
    /// Lists loaded pictures and shapes for `take_uploads`. Set it when a renderer takes them from there.
    @sack.Saved(skip: "a setting of the store that runs")
    pub track_uploads: bool = false
    /// Hands the vertices of models over in their small form, which takes less than half the memory of the card.
    /// `Grid` says what a shader does with it.
    @sack.Saved(skip: "a setting of the store that runs")
    pub small_uploads: bool = false
    /// Gives the pixels and vertices of each asset to the renderer alone, so that nothing is in memory twice. `get` then
    /// finds everything else: the sizes of the mips, nodes, materials, bounds. The arrays themselves are empty.
    /// Leave it off for shapes that the game looks into, such as the ground that things collide with. Set it before the
    /// first `load`.
    @sack.Saved(skip: "a setting of the store that runs")
    pub drop_uploaded: bool = false
    /// How many bytes each step copies to the graphics card, by the plan that a `limit` goes by. A step is one call of
    /// `exchange`, or of `work`. Let the renderer take at
    /// least as much for each step. Then the real memory stays under the limit too.
    @sack.Saved(skip: "a setting of the store that runs")
    pub copy_step: u64 = 4_194_304
    // private state
}

/// A store with nothing in it.
pub fn Assets.new() -> Assets

/// A store whose handles fit no store of another name, for a program that has several.
pub fn Assets.named(name: str) -> Assets

/// Forgets the calls that were refused, for a tool that has shown them.
pub fn Assets.clear_problems(mut a: Assets)

/// What `load` loads with an asset.
pub struct LoadHow {
    /// The pictures that a model shows. A game that only takes the joints and the clips of a character leaves them out:
    /// `store.load<assets.Model>("hero.glb", pictures: false)`. The model is then `Ready` as soon as its own file is read,
    /// and `texture` finds nothing. When anybody else asks for the same model with its pictures, they come too.
    pub pictures: bool = true
}

/// Asks for the asset at `path`, and gives its handle at once. Asking again for the same path and
/// type gives the same handle and loads nothing twice. A path starts at the asset folder and has `/`
/// between folders. Any other path is refused, and `state` says why.
pub fn Assets.load<T: Asset>(mut a: Assets, path: str, how: LoadHow = LoadHow {}) -> Handle<T>

/// Asks for a file by its name alone, for a tool that has a folder and no program, such as one that bakes. `kind_of`
/// tells what it is. Text is taken as bytes, because nobody has said that the game reads it as text: a licence may
/// be in any encoding. A baked file is passed over, because its source brings it.
pub fn Assets.load_by_name(mut a: Assets, path: str)

/// The asset, once it and everything it needs are loaded. Until then it finds nothing, also when the file of a
/// model is there and one of its pictures is not.
pub fn Assets.get<T: Asset>(a: Assets, h: Handle<T>) -> Option<view T> from

/// Gives a loaded model one shape for all its solid surfaces, as `detail.dense` makes it. A program that bakes calls it before
/// `baked_files`. False when the model is not there.
pub fn Assets.set_dense(mut a: Assets, h: Handle<Model>, move dense: Vec<u8>) -> bool

/// Gives a loaded model simpler versions, by mesh and then by surface, as `engine/detail` makes them. A program that bakes calls
/// it before `baked_files`. It says false, and changes nothing, when the model is not there or the lists do not fit it.
pub fn Assets.set_levels(mut a: Assets, h: Handle<Model>, levels: Vec<Vec<Vec<Level>>>) -> bool

/// How far the asset is.
pub fn Assets.state<T: Asset>(a: Assets, h: Handle<T>) -> State

/// Rises each time the asset is loaded. 0 before the first load. A restore takes it back to what it
/// was then.
pub fn Assets.version<T: Asset>(a: Assets, h: Handle<T>) -> u64

/// Whether the value it has now came out of a baked file. It is false for one that was loaded from its
/// source, also because its baked file was too old.
pub fn Assets.came_baked<T: Asset>(a: Assets, h: Handle<T>) -> bool

/// Rises by one each time the asset or anything it needs was loaded, however many ways lead there. Something
/// that was made of the whole, such as a list of draws, is made anew when it changes.
pub fn Assets.changes<T: Asset>(a: Assets, h: Handle<T>) -> u64

/// The path it was asked for by.
pub fn Assets.path<T: Asset>(a: Assets, h: Handle<T>) -> str

/// The texture that a slot of a material reads. `owner` is the `Model` or the `MaterialFile` that has the
/// material. The slot's type says how to read the texture.
pub fn Assets.texture<T: Asset, O: Asset>(a: Assets, owner: Handle<O>, slot: Slot<T>) -> Option<Handle<T>>

/// The image a sheet cuts up, once the sheet is loaded.
pub fn Assets.sheet_texture(a: Assets, sheet: Handle<Sheet>) -> Option<Handle<ColorTexture>>

/// How far a store is with everything it was asked for: `ready` of `all`.
@derive(Copy, Eq, Show)
pub struct Progress {
    pub ready: u64
    /// Files that could not be used. `Assets.problems` says why.
    pub failed: u64
    pub all: u64
}

/// How much is done, from 0 to 1, for a bar on a loading screen. Failed files count as done, so the bar gets
/// to its end.
pub fn Progress.part(p: Progress) -> f32

/// Counts the assets by how far they are. A model names its pictures only once it is read, so `all` may still
/// grow while something is on its way. It leaves out what `waiting` leaves out.
pub fn Assets.progress(a: Assets) -> Progress

/// How many assets are still on their way. A loading screen waits for 0, and gets there: it leaves out what cannot come
/// as things are, because `limit` is full. That comes later, when there is room, or when `touch` names what was only
/// loaded ahead.
pub fn Assets.waiting(a: Assets) -> u64

/// Everything that is wrong: each asset whose file cannot be used or does not fit, and each call that was refused. After
/// a failed reload the asset is still `Ready` with its old value, and this is where the reason is. A game
/// without mistakes has none, so a test can say `assert store.problems() == []`.
///
/// When nothing else is wrong, it tells that files were asked for and nobody has read one yet, which is how a
/// game without a call of `exchange` looks. That goes away with the first `exchange` or `take_wants`.
pub fn Assets.problems(a: Assets) -> Vec<Problem>

/// What the game asked for or shows and what that needs, as far as it is not there, in the order in which it was asked for.
/// `why` is empty for what is on its way, and else says why it cannot be used. A loading page lists these. When `waiting`
/// is 0, each of them has failed.
///
/// It leaves out what is no fault and not on its way either: what waits for room under `limit`, as `waiting` does, and what
/// was evicted. `problems` names what is in use and finds no room. And of a model that is not there it names the file, and
/// not the pictures inside. In a test without files it names nothing that failed, because that says nothing about the game.
pub fn Assets.missing(a: Assets) -> Vec<Problem>

/// Rises with each file that arrives and with each piece of work, also in the middle of a large file. A loading page that
/// sees it stand still for long while `waiting` is not 0 can say so. It counts work and not time, so it is the same each
/// time that a recorded run is played back. Only that it rises means something.
pub fn Assets.done(a: Assets) -> u64

/// Says that the file at `path` changed. Every asset that was read from it is loaded again, and
/// keeps its handle and its old value until the new one is there. What was known of the old file is forgotten, also
/// that it was damaged or too large. Says whether there was one.
pub fn Assets.reload(mut a: Assets, path: str) -> bool

/// Marks the asset and what it needs as used in this frame, so they stay. Asks again for
/// what was evicted. Call it for everything on screen, in each `fixed_update` or in each `update`.
///
/// What a fixed step touched counts until the next one, because the screen shows it until then: for several frames where
/// the screen is faster than the game, and for the whole time that the game is paused.
pub fn Assets.touch<T: Asset>(mut a: Assets, h: Handle<T>)

/// Drops the asset's value and stops loading it. Its handle stays right.
pub fn Assets.evict<T: Asset>(mut a: Assets, h: Handle<T>)

/// How much one call of `exchange` does.
@derive(Copy)
pub struct Exchange {
    /// Nanoseconds of loading, as `work` counts them. Two milliseconds of a frame's sixteen.
    pub budget: u64 = 2_000_000
}

/// A game's whole part in loading. It sends what the store wants to the host, takes in the files that came,
/// and does a slice of the work. Call it once in each `update`, before the systems that use the assets:
/// `w.assets.exchange(mut cx)`. In `fixed_update` it would stand still with a game that is
/// paused, as behind a loading page. Each call is one step of the store.
///
/// What `problems` of the store says goes to `cx.problems` too, so the terminal and a test show it. A test
/// without files, such as `sack.try_game`, does not hear of the files that are missing.
///
/// The host reads the files on a thread of its own, so nothing here waits for a disk. Files arrive as part
/// of a frame, so a run that is played back gets the same answers in the same frames.
pub fn Assets.exchange(mut a: Assets, mut cx: sack.Ctx, how: Exchange = Exchange {})
```

## `asset.blood`: The kinds of asset

```blood
/// A type the store can load: `Model`, `ColorTexture`, `DataTexture`, `LightTexture`, `Sound`,
/// `Sheet`, `MaterialFile`, `AssetList`, `Text` or `Bytes`.
/// Only this package implements it.
pub trait Asset {
    fn kind() -> Kind

    /// Called by the store: the loaded value in this entry.
    fn find(a: Assets, at: u64) -> Option<view Self> from { a }

    /// Called by `bake`: writes the value.
    fn pack(x: Self, mut p: Packer)

    /// Called when a loader is done: the value it made.
    fn take(mut l: Loader) -> Option<Self>
}
```

## `types.blood`: Models, pictures, sounds and sheets as plain data

```blood
/// A glTF file: a tree of nodes, and what hangs in it.
@derive(Eq)
pub struct Model {
    pub nodes: Vec<Node> = []
    /// Every node once, parents before their children. Walk it to turn local transforms into
    /// world transforms in one pass.
    pub order: Vec<u32> = []
    /// At least one. A file without scenes gets one that holds every node without a parent.
    pub scenes: Vec<Scene> = []
    /// The scene to show first.
    pub scene: u32 = 0
    pub meshes: Vec<Mesh> = []
    pub materials: Vec<Material> = []
    /// The pictures that material slots index.
    pub images: Vec<ImageSource> = []
    pub skins: Vec<Skin> = []
    pub clips: Vec<Clip> = []
    pub cameras: Vec<Camera> = []
    pub lights: Vec<Light> = []
    /// What the file asks for and the engine cannot show, in words. The model is of use all the same. A store has these lines among
    /// its `problems`.
    pub notes: Vec<str> = []
    /// Whether somebody looked for simpler versions of its surfaces. `Assets.set_levels` sets it, also when there are none. A running
    /// game looks for them itself in a model that was baked without.
    pub refined: bool = false
    /// All that `solid_places` names in one shape of its own, for a model of very many triangles, and empty for others. `engine/detail`
    /// makes it, `engine/platform` hands it to the renderer, and this package only keeps the bytes. `Assets.set_dense` sets it.
    pub dense: Vec<u8> = []
}

/// A surface where a node shows it.
@derive(Copy, Eq, Show)
pub struct Shown { pub node: u32, pub mesh: u32, pub surface: u32 }

/// The surfaces that never bend, change their shape or let anything through: one entry for each node that shows one, in the order of the
/// nodes.
pub fn Model.solid_places(m: Model) -> Vec<Shown>

/// One set of nodes to show together.
@derive(Eq)
pub struct Scene {
    pub name: str = ""
    /// The nodes at the top of the scene.
    pub roots: Vec<u32> = []
}

/// A place in the tree. Its local transform is scale, then rotation, then translation.
@derive(Eq)
pub struct Node {
    pub name: str = ""
    pub parent: Option<u32> = .None
    pub children: Vec<u32> = []
    pub translation: math.Vec3 = math.Vec3.ZERO
    pub rotation: math.Quat = math.Quat.IDENTITY
    pub scale: math.Vec3 = math.Vec3.ONE
    pub mesh: Option<u32> = .None
    pub skin: Option<u32> = .None
    pub camera: Option<u32> = .None
    pub light: Option<u32> = .None
    /// Morph weights that replace the mesh's. Empty keeps the mesh's.
    pub weights: Vec<f32> = []
}

/// The local transform as a matrix.
pub fn Node.matrix(n: Node) -> math.Mat4

/// The world matrix of every node in its rest pose, by node index.
pub fn Model.world_matrices(m: Model) -> Vec<math.Mat4>

/// One bone of `Bones`: a node of the model, and how a mesh hangs on it.
@derive(Copy)
pub struct Bone {
    pub node: u32
    /// The place in the list of the bone it hangs on.
    pub parent: Option<u32> = .None
    /// It is the same joint as `parent` once more, for a mesh that was bound to it in another pose. It moves with it.
    pub again: bool = false
    /// From the mesh to this bone in the pose that the mesh was made in. `.None` for a node that no mesh hangs on.
    pub inverse_bind: Option<math.Mat4> = .None
}

/// The one skeleton of a model, over all its skins, with a number for each bone. An animation makes a row for each, and
/// `of_joint` and `of_mesh` say which of them move a mesh. Whoever bends a model and whoever shows it take the numbers
/// from here, so they mean the same bones.
pub struct Bones {
    pub all: Vec<Bone> = []
    /// Differs between models whose bones have other names, other parents or other bind matrices. Never 0.
    pub mark: u64 = 0
    // private state
}

/// The bone of joint `joint` of a skin, as `Surface.joints` names it.
pub fn Bones.of_joint(b: Bones, skin: u32, joint: u16) -> u32

/// The bone that a mesh without weights follows, such as a cape or a sword, and the matrix that puts its vertices where that
/// bone takes them from. `.None` for a node outside of the skeleton.
pub fn Bones.of_mesh(b: Bones, node: u32) -> Option<(u32, math.Mat4)>

/// The skeleton of the model. Empty without a skin.
///
/// The joints of the skins come first, those of the first skin in its own order. A joint that several skins name is one bone,
/// and one more for each other bind matrix that it has. After them come the nodes above and between them, and the nodes in
/// the skeleton that carry a mesh of their own. Such a mesh has no weights. It follows its node, as if every vertex had that
/// one joint.
pub fn Model.bones(m: Model) -> Bones

/// The rows that show the model as its file has it at rest, three for each bone: what a renderer takes when nobody bends the
/// model. Without them a mesh stands in the space that it was bound in, which for many files is a hundred times too large.
pub fn Bones.at_rest(b: Bones, m: Model) -> Vec<math.Vec4>

/// Geometry that one node draws. Each surface has one material.
@derive(Eq)
pub struct Mesh {
    pub name: str = ""
    pub surfaces: Vec<Surface> = []
    /// The weight of each morph at rest. Its length is the morph count of every surface.
    pub weights: Vec<f32> = []
    /// The name of each morph, or empty when the file has none.
    pub morph_names: Vec<str> = []
}

/// What the indices of a surface join.
@derive(Copy, Eq, Show)
pub enum Topology { Triangles, Lines, Points }

/// Vertices and the list that joins them. One vertex has the same index in every array, and an
/// optional array is either empty or as long as `positions`.
///
/// A surface of triangles always has normals and tangents. Strips, fans and loops are unrolled, so
/// `indices` holds three per triangle, two per line or one per point.
@derive(Eq)
pub struct Surface {
    pub topology: Topology = .Triangles
    pub positions: Vec<math.Vec3> = []
    pub normals: Vec<math.Vec3> = []
    /// `x`, `y`, `z` point along `+U`. The bitangent is `cross(normal, tangent) * w`.
    pub tangents: Vec<math.Vec4> = []
    /// `(0, 0)` is the top left corner of the image.
    pub uv0: Vec<math.Vec2> = []
    pub uv1: Vec<math.Vec2> = []
    /// Linear, not sRGB.
    pub colors: Vec<math.Vec4> = []
    /// Four places in `Skin.joints` per vertex.
    pub joints: Vec<[u16; 4]> = []
    /// How much each of the four counts. They add up to 1.
    pub weights: Vec<math.Vec4> = []
    pub indices: Vec<u32> = []
    /// Simpler versions for far away, from fine to coarse. No reader makes them: a program that bakes adds them.
    pub levels: Vec<Level> = []
    /// `.None` means glTF's default material, which is `Material {}`.
    pub material: Option<u32> = .None
    /// The box around `positions`, before skinning and morphing.
    pub bounds: math.Aabb = math.Aabb.EMPTY
    pub morphs: Vec<Morph> = []
}

/// What one morph adds to each vertex at weight 1. An empty array adds nothing.
@derive(Eq)
pub struct Morph {
    pub positions: Vec<math.Vec3> = []
    pub normals: Vec<math.Vec3> = []
    /// Added to a tangent's `x`, `y`, `z`. Its `w` stays.
    pub tangents: Vec<math.Vec3> = []
}

/// The joints that bend a mesh. A vertex in bind pose moves by
/// `world(joints[j]) * inverse_bind[j]`, and the node that holds the mesh does not count.
@derive(Eq)
pub struct Skin {
    pub name: str = ""
    /// Node indices. `Surface.joints` indexes this list.
    pub joints: Vec<u32> = []
    /// For each joint, the place in `joints` of the nearest joint above it, or -1. A parent may
    /// come after its child, so evaluate in the order of `Model.order`.
    pub parents: Vec<i32> = []
    /// From the mesh to each joint in bind pose. As long as `joints`.
    pub inverse_bind: Vec<math.Mat4> = []
    /// The node the file names as the skeleton's root.
    pub root: Option<u32> = .None
}

/// One animation: tracks that each move one property of one node.
@derive(Eq)
pub struct Clip {
    pub name: str = ""
    /// The last key's time.
    pub duration: f32 = 0.0
    pub tracks: Vec<Track> = []
}

/// What a track moves.
@derive(Copy, Eq, Show)
pub enum Property { Translation, Rotation, Scale, Weights }

/// How a track moves between two keys.
@derive(Copy, Eq, Show)
pub enum Curve {
    /// Holds the earlier key.
    Step
    /// Blends in a line, or on the shortest arc for rotations.
    Linear
    /// A Hermite spline. Each key stores its in-tangent, its value and its out-tangent, and a
    /// tangent is per second.
    Cubic
}

/// Keys over time for one property of one node.
@derive(Eq)
pub struct Track {
    pub node: u32
    pub property: Property
    pub curve: Curve
    /// Numbers per value: 3 for translation and scale, 4 for rotation as `x`, `y`, `z`, `w`, and
    /// the morph count for weights.
    pub width: u32
    /// Seconds, rising.
    pub times: Vec<f32> = []
    /// `width` numbers per key, or `3 * width` when `curve` is `.Cubic`.
    pub values: Vec<f32> = []
}

/// How a surface covers what is behind it.
@derive(Copy, Eq, Show)
pub enum Alpha {
    Opaque
    /// Drawn where alpha is at least `cutoff`, and skipped elsewhere.
    Mask { cutoff: f32 }
    Blend
}

/// A metallic-roughness material. Each factor multiplies its texture. Colours here are linear.
@derive(Eq)
pub struct Material {
    pub name: str = ""
    pub base_color: math.Vec4 = math.Vec4.ONE
    pub base_color_map: Option<Slot<ColorTexture>> = .None
    pub metallic: f32 = 1.0
    pub roughness: f32 = 1.0
    /// Roughness is in green and metallic in blue.
    pub metallic_roughness_map: Option<Slot<DataTexture>> = .None
    pub normal_map: Option<Slot<DataTexture>> = .None
    /// Scales the `x` and `y` of the normal map.
    pub normal_scale: f32 = 1.0
    /// Occlusion is in red.
    pub occlusion_map: Option<Slot<DataTexture>> = .None
    pub occlusion_strength: f32 = 1.0
    /// With the file's emissive strength multiplied in, so it can be above 1.
    pub emissive: math.Vec3 = math.Vec3.ZERO
    pub emissive_map: Option<Slot<ColorTexture>> = .None
    pub alpha: Alpha = .Opaque
    /// The share of light that passes through and takes on the base colour: 0 for all but glass. Glass takes no notice of `alpha`.
    pub clear: f32 = 0.0
    pub double_sided: bool = false
    /// Shows the base colour and ignores light.
    pub unlit: bool = false
}

/// A material's use of one image as a `T`, which is `ColorTexture` or `DataTexture`. The type keeps
/// a normal map out of a colour slot.
@derive(Copy, Eq)
pub struct Slot<T> {
    /// A place in `Model.images`.
    pub image: u32
    /// Which UV set it reads: 0 or 1.
    pub uv_set: u32 = 0
    /// The UV becomes `offset + rotate(rotation) * (scale * uv)`.
    pub offset: math.Vec2 = math.Vec2.ZERO
    pub rotation: f32 = 0.0
    pub scale: math.Vec2 = math.Vec2.ONE
    pub sampler: Sampler = Sampler {}
}

/// What a texture shows past its edges.
@derive(Copy, Eq, Show)
pub enum Wrap { Repeat, Mirror, Clamp }

/// How a texture is read between two pixels, or between two mips.
@derive(Copy, Eq, Show)
pub enum Filter { Nearest, Linear }

/// How a texture is read between its pixels and past its edges.
@derive(Copy, Eq, Show)
pub struct Sampler {
    pub wrap_u: Wrap = .Repeat
    pub wrap_v: Wrap = .Repeat
    /// Up close.
    pub mag: Filter = .Linear
    /// Far away.
    pub min: Filter = .Linear
    /// Between mip levels. `.None` reads the largest level only.
    pub mip: Option<Filter> = .Some(.Linear)
}

/// Where a model's image comes from.
@derive(Eq)
pub enum ImageSource {
    /// A file in the asset folder, by path from the folder's root.
    File { path: str }
    /// The bytes of a PNG or another image file, stored inside the model.
    Embedded { bytes: Vec<u8> }
}

/// A camera that a node can hold.
@derive(Eq)
pub struct Camera {
    pub name: str = ""
    pub lens: Lens
}

/// A camera looks along its node's `-Z`.
@derive(Copy, Eq, Show)
pub enum Lens {
    /// `aspect` is `.None` when the window decides, and `far` is `.None` for no far plane.
    Perspective { fov_y: f32, aspect: Option<f32>, near: f32, far: Option<f32> }
    Orthographic { half_width: f32, half_height: f32, near: f32, far: f32 }
}

/// A light that a node can hold.
@derive(Eq)
pub struct Light {
    pub name: str = ""
    pub shape: LightShape
    /// Linear.
    pub color: math.Vec3 = math.Vec3.ONE
    /// Lux for a sun and candela for the others.
    pub intensity: f32 = 1.0
    /// The distance where it stops, or `.None` for no end.
    pub range: Option<f32> = .None
}

/// A sun and a spot shine along their node's `-Z`.
@derive(Copy, Eq, Show)
pub enum LightShape {
    Sun
    Point
    /// Full inside `inner` and dark outside `outer`, both measured from the middle of the cone.
    Spot { inner: f32, outer: f32 }
}

/// How the pixels of a texture lie in memory. Each has the format of the same name in `gpu.Format`.
@derive(Copy, Eq, Show)
pub enum PixelFormat {
    /// Four bytes a pixel.
    Rgba8
    /// Four 16-bit floats a pixel, for light brighter than 1.
    Rgba16Float
    /// Blocks of 4 by 4 pixels in 16 bytes: colours, with or without alpha.
    Bc7
    /// Blocks in 16 bytes: a normal's `x` and `y`. A shader finds `z`, as `sqrt(1 - x * x - y * y)`.
    Bc5
    /// Blocks in 8 bytes: one channel, red.
    Bc4
    /// Blocks in 16 bytes: light brighter than 1.
    Bc6hFloat
}

/// One size of a texture, the top row first. Alpha is not premultiplied.
@derive(Eq)
pub struct Mip {
    pub w: u32
    pub h: u32
    /// The pixels in the texture's `format`. Without a word about packing they are `Rgba8`: a store unpacks
    /// what was baked in blocks, unless `Assets.blocks` is set.
    pub rgba: Vec<u8>
}

/// A picture of colours. Its red, green and blue are sRGB, so upload it to an sRGB format.
@derive(Eq)
pub struct ColorTexture {
    /// The full size first, each next one half as large, down to one pixel.
    pub mips: Vec<Mip>
    /// `Rgba8`, or `Bc7` when the store keeps blocks.
    pub format: PixelFormat = .Rgba8
}

/// A picture of numbers, such as a normal map. Its channels are linear, so upload it to a plain
/// format.
@derive(Eq)
pub struct DataTexture {
    /// The full size first, each next one half as large, down to one pixel.
    pub mips: Vec<Mip>
    /// `Rgba8`, or `Bc7`, `Bc5` or `Bc4` when the store keeps blocks.
    pub format: PixelFormat = .Rgba8
}

/// A picture of light, such as a sky. Its numbers are linear and may be far above 1.
@derive(Eq)
pub struct LightTexture {
    /// The full size first, each next one half as large, down to one pixel.
    pub mips: Vec<Mip>
    /// `Rgba16Float`, or `Bc6hFloat` when the store keeps blocks.
    pub format: PixelFormat = .Rgba16Float
}

/// The samples of a sound, for a game that reads them. To play a file, `w.sound.mixer.load(mut cx, SONG)` of `engine/sound` is
/// enough: it needs no store, and keeps a long song small.
@derive(Eq)
pub struct Sound {
    /// Samples a second on each channel.
    pub rate: u32
    pub channels: u32
    /// From -1 to 1. The channels take turns: left, right, left, right.
    pub samples: Vec<f32>
}

/// How many samples each channel has.
pub fn Sound.frames(s: Sound) -> u64

/// Seconds.
pub fn Sound.duration(s: Sound) -> f32
```

## `material.blood`: Materials, lists, text and bytes, and the kind of a file

```blood
/// A material from a file of its own, for shapes that a game makes in code and for models that share a look.
///
/// It is a JSON file whose name ends in `.material.json`. Every field may be left out. `like` names another
/// material file, whose fields count where this one says nothing. Paths start at the folder of the file.
///
/// ```json
/// {
/// "like": "wood.material.json",
/// "base_color": [0.8, 0.5, 0.3, 1.0],
/// "base_color_map": "oak.png",
/// "normal_map": "oak_normal.png",
/// "roughness": 0.7
/// }
/// ```
///
/// The other fields are `metallic`, `metallic_roughness_map`, `normal_scale`, `occlusion_map`,
/// `occlusion_strength`, `emissive`, `emissive_map`, `alpha` (`"opaque"`, `"mask"` or `"blend"`), `cutoff`,
/// `clear` (for glass, from 0 to 1), `double_sided`, `unlit`, `wrap` (`"repeat"`, `"mirror"` or `"clamp"`) and `filter` (`"linear"` or
/// `"nearest"`). They mean what the fields of `Material` mean.
@derive(Eq)
pub struct MaterialFile {
    /// With the fields of `like` filled in, once that is loaded too.
    pub material: Material
    /// The paths of the pictures that its slots index.
    pub images: Vec<str>
    /// The file it is like.
    pub like: Option<str>
    // private state
}

/// Reads a material file. `path` is where it is, because the files it names are relative to it.
pub fn read_material(path: str, bytes: [u8]) -> MaterialFile fails { Error }

/// A list of assets that belong together, such as all that a level needs. Load the list, and it is ready once
/// everything on it is.
///
/// It is a JSON file whose name ends in `.list.json`. Paths start at the folder of the file. What each file is
/// loaded as follows from the end of its name, as `kind_of` tells. A list may name other lists.
///
/// ```json
/// { "needs": ["models/crate.glb", "art/hero.sheet.json", "sfx/hop.wav", "forest.list.json"] }
/// ```
@derive(Eq)
pub struct AssetList {
    /// From the asset folder.
    pub needs: Vec<str>
    // private state
}

/// Reads a list. `path` is where it is.
pub fn read_list(path: str, bytes: [u8]) -> AssetList fails { Error }

/// What a file is loaded as when only its name is known, as in a list and in a tool that bakes a folder.
/// Any other file is `Bytes`.
pub fn kind_of(path: str) -> Kind

/// A text file: a dialogue, a table, a level as letters.
@derive(Eq)
pub struct Text {
    pub text: str
    // private state
}

/// Reads UTF-8. A mark for the order of bytes in front of the text is dropped.
pub fn read_text(bytes: [u8]) -> Text fails { Error }

/// A file that the store does not look into: a font for the package that draws text, or a format of the
/// game's own.
@derive(Eq)
pub struct Bytes { pub bytes: Vec<u8> }
```

## `detail.blood`: Joined vertices, a new order, and simpler versions of a shape

```blood
/// A simpler version of a surface. It uses the vertices of the surface, so it is only a list of indices.
@derive(Eq)
pub struct Level {
    pub indices: Vec<u32> = []
    /// How far the simpler shape is from the full one, in the units of the mesh.
    pub error: f32 = 0.0
    /// The distance that points moved, without counting changed shading or texture places. Unknown uses `error` as a safe bound.
    pub distance: Option<f32> = .None
}

/// The simplest level whose error is at most `most`: 0 for the full surface, 1 for `levels[0]` and so on.
///
/// A pixel at a distance of `d` metres is `d * 2 * tan(fov_y / 2) / height` metres large. Pass that, divided by
/// the scale of the node, and nobody sees the change.
pub fn Surface.level_for(s: Surface, most: f32) -> u64

/// The triangles of a level, where 0 is the full surface. A level that does not exist is the last one.
pub fn Surface.level(s: Surface, level: u64) -> [u32] from

/// For each vertex, the first one that is equal to it in every array: also in joints, weights and morphs.
pub fn Surface.same_vertices(s: Surface) -> Vec<u32>

/// The surface with equal vertices joined. A picture of it is the same to the last bit.
pub fn Surface.welded(s: Surface) -> Surface

/// The surface with its triangles in the order of `indices`, which name vertices of `s`, and its vertices in the
/// order in which the triangles use them first. A vertex that no triangle uses is left out. A graphics card then
/// reads its vertices from front to back. It fails when an index names no vertex.
pub fn Surface.reordered(s: Surface, indices: Vec<u32>) -> Surface fails { Error }
```

## `small.blood`: Vertices in less than half the memory

```blood
/// Whole numbers from 0 to 65,535 stand for `from + step * n`.
///
/// `step` is a power of two and `from` is a multiple of it. All surfaces of a mesh have the same step, so two of
/// them that touch agree on the border to the last bit, and no crack opens.
@derive(Copy, Eq)
pub struct Grid {
    pub from: math.Vec3 = math.Vec3.ZERO
    /// 0 when the array is in its full form.
    pub step: f32 = 0.0
}
```

## `shading.blood`: Normals and tangents that a file leaves out

```blood
/// Gives every triangle its own flat normal, as glTF asks for a surface without normals. Vertices
/// are copied only where triangles that share one face different ways.
pub fn add_flat_normals(mut s: Surface)

/// Gives a surface of triangles tangents that point along `+U` of the UV set the normal map uses.
/// It needs normals. Vertices are copied where two groups of triangles share one. Without UVs the
/// tangents are at a right angle to the normals and otherwise arbitrary.
pub fn add_tangents(mut s: Surface, uv_set: u32)
```

## `upload.blood`: Pieces for the graphics card

```blood
/// One piece of an asset to copy to the graphics card.
@derive(Eq, Show)
pub struct Upload {
    pub path: str
    pub kind: Kind
    /// Which loaded version it is a piece of. Each has a number of its own, and a later one a higher number, also after
    /// the game was taken back to a snapshot.
    pub number: u64
    /// Which array: `Pixels` of a picture, or one array of a surface.
    pub role: Role
    /// The mip level, or the number of the surface, counted through the meshes in order.
    pub owner: u32
    /// Where it goes, in bytes from the start of the array. For a picture that is a whole row, of pixels or of
    /// blocks.
    pub from: u64
    pub len: u64
    /// The size of the whole array.
    pub total: u64
    /// The size of the mip in pixels, and what they are made of. 0 for a surface.
    pub w: u32
    pub h: u32
    /// The size of the largest mip. The first piece is of the smallest one, so this is what a texture is made
    /// with: `full_w` by `full_h`, and `owner + 1` mips.
    pub full_w: u32
    pub full_h: u32
    pub format: PixelFormat
    /// Bytes per element of a surface's array, or per pixel or block. With `Assets.small_uploads` it tells whether
    /// the array is in its small form, and then `grid` is the one its numbers count along.
    pub stride: u32
    pub grid: Grid
    /// Whether the asset is complete with it.
    pub last: bool
}

/// Something that the renderer has on the graphics card and that the store no longer has.
@derive(Eq, Show)
pub struct Freed {
    pub path: str
    /// One picture can be there twice, as colours and as numbers.
    pub kind: Kind
    /// The highest `Upload.number` that the renderer was given of it.
    pub number: u64
}

/// The next pieces to copy, at most `budget` bytes of them in all, and at most `pieces` of them. A piece that is
/// larger than what is left of the budget is cut at a whole row or element. Only a single row that is longer than
/// the budget goes over it, and then it comes alone.
///
/// `upload_bytes` and `upload_mip` have the bytes of these pieces until the next call of `take_uploads`, whatever
/// happens in the game until then: more steps, an eviction or a new version.
pub fn Assets.take_uploads(mut a: Assets, budget: u64, pieces: u64 = 1_000_000) -> Vec<Upload>

/// What the renderer must give back, because the store has evicted it. Ask once in each frame, before `take_uploads`,
/// and release everything that you have by that path and kind. An asset is in here `in_flight` calls after the last frame
/// that may have read it or copied to it, so the card is done with it.
///
/// A new version of something that is shown is not in here. Release the old one when the piece with `last` comes.
pub fn Assets.take_freed(mut a: Assets) -> Vec<Freed>

/// How many bytes wait to be copied.
pub fn Assets.uploads_waiting(a: Assets) -> u64

/// The whole mip that a piece of a picture is from, without a copy: for a card that takes a mip at a time, once
/// its last piece is here, which is the one with `from + len == total`. `.None` for a shape, and when the pieces of
/// another call are here.
pub fn Assets.upload_mip(a: Assets, u: Upload) -> Option<view Mip> from

/// The bytes of a piece, as the graphics card takes them. Empty when the pieces of another call are here.
pub fn Assets.upload_bytes(a: Assets, u: Upload) -> Vec<u8>
```

## `bake.blood`: Baked files

```blood
/// Rises when the format changes, and when `engine/detail` makes other simpler versions of models than before. A file of another
/// version is refused. When its source is there, a store reads that, and `sack bake` makes the baked file anew.
pub const BAKE_VERSION: u32 = 6

/// What kind of asset a file or a handle is.
@derive(Copy, Eq, Show, sack.Saved)
pub enum Kind { Model, Color, Data, Sound, Sheet, Light, Material, List, Text, Bytes }

/// Where the baked form of a file goes: `hero.png` as a `ColorTexture` is `hero.png.color.baked`.
/// One picture can be baked both as colours and as data, so the name says which.
pub fn baked_name<T: Asset>(path: str) -> str

/// What a blob holds.
@derive(Copy, Eq, Show)
pub enum Role { Positions, Normals, Tangents, Uv0, Uv1, Colors, Joints, Weights, Indices, MorphPositions, MorphNormals, MorphTangents, Pixels, Samples, Bytes, Matrices, Keys, LevelIndices }

/// One array in a baked file: `bytes[b.from..(b.from + b.len)]`.
@derive(Copy, Eq, Show)
pub struct Blob {
    pub role: Role
    /// The mip level of `Pixels`. For geometry the surface it belongs to, counted through the
    /// meshes in order.
    pub owner: u32
    pub from: u64
    pub len: u64
    /// Bytes per element. For the arrays of a surface it tells the full form from the small one.
    pub stride: u32
}

/// What the header of a baked file says.
@derive(Copy, Eq, Show)
pub struct BakedInfo {
    pub kind: Kind
    pub version: u32
    pub source: u64
    pub content: u64
    /// `BakeOptions.settings` of the options it was baked with.
    pub settings: u64 = 0
}

/// A file that an asset was made from, and the `xxh64` of its bytes with seed 0.
@derive(Eq, Show, sack.Saved)
pub struct SourceFile { pub path: str, pub hash: u64 }

/// How to bake.
pub struct BakeOptions {
    /// What the asset was made from. A store compares these with the files that are there now.
    pub files: Vec<SourceFile> = []
    /// Packs pictures in blocks, in a quarter of the memory. It costs a little quality, which
    /// `blood run --release asset_check.blocks.main` measures, and some seconds for a large picture.
    pub blocks: bool = false
    /// What a `DataTexture` is read for.
    pub channels: Channels = .All
    /// How much time packing may take.
    pub effort: bc.Effort = .Best
    /// Stores the vertices of a model in less than half the memory, in the small form that `Grid` is a part of.
    /// A position moves by at most a 65,534th of the largest side of the mesh. Loading gives plain numbers again.
    pub small: bool = false
    /// A number of your own that says what your program did to the asset before it baked it. Choose another
    /// when you change that, and `needs_baking` asks for a new bake.
    pub recipe: u64 = 0
}

/// A number that changes when any option changes that has a say in the result.
pub fn BakeOptions.settings(o: BakeOptions) -> u64

/// Whether these are the bytes of a baked file. The store takes either form for any asset.
pub fn is_baked(bytes: [u8]) -> bool

/// The hash to bake with: of the source file and of the other files it was made from, in any order.
/// Compare it with `BakedInfo.source` to see whether a baked file is still right.
pub fn source_hash(bytes: [u8], files: Vec<File>) -> u64

/// Reads and checks the header, without looking at the content.
pub fn baked_info(d: [u8]) -> BakedInfo fails { Error }

/// Every array in a baked file. Fails when the file is damaged.
pub fn baked_blobs(d: [u8]) -> Vec<Blob> fails { Error }

/// The files that a baked file was made from. It reads no more than the header and the start of the
/// record, so it is quick on a large file.
pub fn baked_sources(d: [u8]) -> Vec<SourceFile> fails { Error }

/// Collects an asset's arrays and its record. Only `bake` makes one.
pub struct Packer {
    // private state
}

/// Turns an asset into its baked file. `source` is the `source_hash` of what it was read from. The same
/// asset and options always give the same bytes.
pub fn bake<T: Asset>(x: T, source: u64, how: BakeOptions = BakeOptions {}) -> Vec<u8>

/// Reads a whole baked file at once. `Loader` does the same in steps.
pub fn read_baked<T: Asset>(move bytes: Vec<u8>) -> T fails { Error }

/// Reads a baked picture and leaves it in blocks, when it was baked so. `read_baked` unpacks them.
pub fn read_blocks(move bytes: Vec<u8>) -> ColorTexture fails { Error }
```

## `manifest.blood`: What a finished game holds, and what must be baked again

```blood
/// Why a baked file must be made again, or `.None` when it is as new baking would make it. `files` are the
/// sources as they are now, and `how` are the options that would be used.
///
/// It reads the header and the list of sources, and not the content. Two bakes with the same sources, options
/// and version give the same bytes, so a tool may leave such a file as it is.
pub fn needs_baking(baked: [u8], files: Vec<SourceFile>, how: BakeOptions = BakeOptions {}) -> Option<str>

/// One file of a released folder.
@derive(Eq, std.Json)
pub struct Shipped {
    /// The file, from the asset folder: a baked one, or one that has no baked form.
    pub path: str
    /// The asset it holds, as the game asks for it.
    pub asset: str
    pub bytes: u64
    /// The `xxh64` of its bytes as 16 hex digits.
    pub hash: str
    /// The files that it needs.
    pub needs: Vec<str>
}

/// The list of all files of a released folder. A tool writes it beside them as `manifest.json`.
@derive(Eq, std.Json)
pub struct Manifest {
    pub format: u64 = 1
    pub files: Vec<Shipped> = []
}

/// The manifest of `files`, which `baked_files` of this store made. Sorted by path, so the same folder gives
/// the same text.
pub fn Assets.manifest(a: Assets, files: Vec<File>) -> Manifest

/// Adds a file that no store made, such as a sound that a tool leaves as it is, or a baked file whose source is gone.
pub fn Manifest.add(mut m: Manifest, f: File)

/// Asks a store for everything the manifest names, each as what it was baked as. A test of a finished game
/// loads all of it, and `Assets.problems` then says what is wrong.
pub fn Manifest.load_all(m: Manifest, mut a: Assets)

/// The manifest as JSON, which `parse` reads.
pub fn Manifest.text(m: Manifest) -> str

/// Reads the text of a manifest.
pub fn Manifest.parse(text: str) -> Manifest fails { Error }

/// A file that is there: its path, its size, and the `xxh64` of its bytes with seed 0.
@derive(Eq, Show)
pub struct Present { pub path: str, pub bytes: u64, pub hash: u64 }

/// What is wrong with a folder: files that are missing or damaged, with everything that needs them. Files that
/// the manifest does not name are left out.
pub fn Manifest.check(m: Manifest, there: Vec<Present>) -> Vec<Problem>
```

## `atlas.blood`: Many pictures in one

```blood
/// A picture for an atlas.
pub struct AtlasPart {
    pub name: str
    pub w: u32
    pub h: u32
    /// Four bytes a pixel, the top row first.
    pub rgba: Vec<u8>
    pub pivot: math.Vec2 = math.Vec2 { x: 0.5, y: 0.5 }
}

/// How `make_atlas` lays pictures out.
@derive(Copy)
pub struct AtlasOptions {
    /// How many mips, with the full size, show each picture without a trace of its neighbours. Around every
    /// picture its edge is repeated for `2^(levels - 1)` pixels. A renderer sets this as the last mip it reads.
    pub levels: u32 = 4
    /// The longest side of the atlas.
    pub most: u32 = 4096
}

/// An atlas and the frames in it. `sheet.image` is the path that was given.
pub struct Atlas {
    pub texture: ColorTexture
    pub sheet: Sheet
    /// `AtlasOptions.levels`: the mips that are free of neighbours.
    pub levels: u32
}

/// Lays the pictures out in rows, the tall ones first, in an atlas whose sides are powers of two.
pub fn make_atlas(path: str, parts: Vec<AtlasPart>, how: AtlasOptions = AtlasOptions {}) -> Atlas fails { Error }

/// The sheet as the JSON text that `read_sheet` reads. `image` is written as it is, so give the sheet's file
/// the same folder as the picture, or change the path.
pub fn Sheet.to_json(s: Sheet, image: str) -> str
```

## `texture.blood`: Reading pictures, and packing them in blocks

```blood
/// Decodes a PNG, JPEG, WebP, BMP, QOI, GIF or PPM file as colours, with all its mips.
pub fn read_color_texture(bytes: [u8]) -> ColorTexture fails { Error }

/// Decodes the same kinds of file as plain numbers, with all its mips.
pub fn read_data_texture(bytes: [u8]) -> DataTexture fails { Error }

/// Which channels of a `DataTexture` a game reads. It decides how the texture is packed.
@derive(Copy, Eq, Show)
pub enum Channels {
    /// Any of the four. Packed as BC7.
    All
    /// A normal map: `x` in red and `y` in green. Packed as BC5, which has the least error in both.
    Normal
    /// Red alone, such as a mask. Packed as BC4, in half the memory of the others.
    Red
}

/// The picture with plain pixels, for code that reads or draws them itself. One that is plain already comes
/// back as it is.
pub fn ColorTexture.unpacked(t: ColorTexture) -> ColorTexture fails { Error }

/// The same for numbers.
pub fn DataTexture.unpacked(t: DataTexture) -> DataTexture fails { Error }

/// Decodes a Radiance `.hdr` file as light, with all its mips.
pub fn read_light_texture(bytes: [u8]) -> LightTexture fails { Error }
```

## `gltf.blood`: Reading glTF

```blood
/// A file and its content.
pub struct File {
    pub path: str
    pub bytes: Vec<u8>
}

/// Reads a whole glTF or GLB file at once. `files` holds the other files it names, by path from
/// the asset folder. `Gltf` does the same in steps.
pub fn read_gltf(path: str, move bytes: Vec<u8>, move files: Vec<File>) -> Model fails { Error }

/// A glTF file on its way to a `Model`. Open it, give it the files it misses, then call `step`
/// until it says there is no more.
pub struct Gltf {
    // private state
}

/// Reads the structure of the file. `path` is where the file is, because the files it names are
/// relative to it.
pub fn Gltf.open(path: str, move bytes: Vec<u8>) -> Gltf fails { Error }

/// The paths of the files it still needs.
pub fn Gltf.missing(g: Gltf) -> Vec<str>

/// Hands over a file that `missing` named. Any other file is ignored.
pub fn Gltf.give(mut g: Gltf, path: str, move bytes: Vec<u8>) fails { Error }

/// About how many nanoseconds the next step takes on the machine this was measured on. 0 when
/// there is no next step.
pub fn Gltf.next_cost(g: Gltf) -> u64

/// Does one piece of the work. Says whether there is more. Fails while a file is missing.
pub fn Gltf.step(mut g: Gltf) -> bool fails { Error }

/// The model. Complete once `step` has said there is no more.
pub fn Gltf.into_model(move g: Gltf) -> Model
```

## `gltf_schema.blood`: Where a slot of a material reads its picture

```blood
/// Where the slot reads the image for this vertex UV.
pub fn Slot.place<T>(s: Slot<T>, uv: math.Vec2) -> math.Vec2
```

## `sound.blood`: Reading sounds

```blood
/// Decodes a WAV or FLAC file. WAV may hold 8, 16, 24 or 32-bit whole numbers or 32-bit floats.
pub fn read_sound(bytes: [u8]) -> Sound fails { Error }
```

## `sheet.blood`: Reading sheets

```blood
/// One picture in a sheet.
@derive(Eq)
pub struct Frame {
    pub name: str
    pub x: u32
    pub y: u32
    pub w: u32
    pub h: u32
    pub pivot: math.Vec2 = math.Vec2 { x: 0.5, y: 0.5 }
}

/// A loaded sheet: the image it cuts up, and its frames.
@derive(Eq)
pub struct Sheet {
    /// The path of the image, from the asset folder.
    pub image: str
    /// In the order of the file.
    pub frames: Vec<Frame>
}

/// Reads a sheet. `path` is where the file is, because the image it names is relative to it.
pub fn read_sheet(path: str, bytes: [u8]) -> Sheet fails { Error }

/// The frame with this name.
pub fn Sheet.frame(s: Sheet, name: str) -> Option<view Frame>

/// Fails when a frame reaches past an image of `w` by `h` pixels.
pub fn Sheet.check(s: Sheet, w: u32, h: u32) fails { Error }

/// The UVs of a frame's top left and bottom right corners in an image of `w` by `h` pixels.
pub fn Frame.uv(f: Frame, w: u32, h: u32) -> (math.Vec2, math.Vec2)
```

## `loader.blood`: Loading one file in steps

```blood
/// One file on its way to an asset. It is plain data that touches nothing else, so a host may run
/// it on another thread.
pub struct Loader {
    /// Leaves packed pictures in blocks. Else they are unpacked to plain pixels.
    pub blocks: bool
    // private state
}

/// Takes the bytes of a source file or of a baked one. The work starts with the first `step`.
pub fn Loader.new(kind: Kind, path: str, move bytes: Vec<u8>) -> Loader fails { Error }

/// The other files it needs before it can go on. Only a glTF file with buffers beside it has any,
/// and it knows them after the first step.
pub fn Loader.missing(l: Loader) -> Vec<str>

/// Hands over a file that `missing` named.
pub fn Loader.give(mut l: Loader, path: str, move bytes: Vec<u8>) fails { Error }

/// About how many nanoseconds the next step takes on the machine this was measured on.
pub fn Loader.next_cost(l: Loader) -> u64

/// The most memory it takes until it is done, with the asset it makes. Before `is_sized` it is less than that.
pub fn Loader.peak(l: Loader) -> u64

/// The memory it takes now.
pub fn Loader.size_now(l: Loader) -> u64

/// Does one piece of the work. Says whether there is more.
pub fn Loader.step(mut l: Loader) -> bool fails { Error }
```

## `check.blood`: What a model promises

```blood
/// Fails unless every index in the model names something that exists and every list has the length
/// it promises. Both readers end with it, so nobody has to check a model again.
pub fn check_model(m: Model) fails { Error }
```

## `error.blood`: Errors

```blood
/// Why a file could not become an asset. Bad input always ends here and never in a trap.
@derive(Eq, Show)
pub struct Error {
    /// The part of the file at fault, such as `accessors[3]`.
    pub place: str
    /// What is wrong with it and, where one thing fixes it, what to do.
    pub why: str
}

/// The error as one line: `accessors[3]: ...`.
pub fn Error.text(e: Error) -> str

/// The path that a reference inside a file means. `from` is the path of the file that holds it.
///
/// Paths use `/` and start at the asset folder. A reference that leaves the folder, names a drive
/// or names a web address is refused.
pub fn resolve(from: str, reference: str) -> str fails { Error }
```

## `writer.blood`: Writing small glTF files, for tests

```blood
/// Builds a glTF file: numbers go in as accessors, and the rest as JSON. Tools and tests use it.
///
/// `let p = w.floats("VEC3", points)` gives the accessor's index, and
/// `w.add("\"meshes\":[{\"primitives\":[{\"attributes\":{\"POSITION\":$p}}]}]")` uses it.
pub struct GltfWriter {
    // private state
}

/// A file with nothing in it.
pub fn GltfWriter.new() -> GltfWriter

/// Stores bytes in a buffer view of their own and gives its index. An image inside the file is one.
pub fn GltfWriter.view(mut w: GltfWriter, bytes: [u8]) -> u64

/// `view` with a byte stride, for vertices that hold several attributes.
pub fn GltfWriter.view_with(mut w: GltfWriter, bytes: [u8], stride: u64) -> u64

/// Adds an accessor as JSON and gives its index.
pub fn GltfWriter.accessor(mut w: GltfWriter, json: str) -> u64

/// Adds members to the file's top level: `"nodes":[{"mesh":0}]`.
pub fn GltfWriter.add(mut w: GltfWriter, json: str)

/// Stores 32-bit floats. `kind` is glTF's name for the shape, such as `VEC3`.
pub fn GltfWriter.floats(mut w: GltfWriter, kind: str, values: [f32]) -> u64

/// Stores unsigned 32-bit numbers.
pub fn GltfWriter.words(mut w: GltfWriter, kind: str, values: [u32]) -> u64

/// Stores unsigned 16-bit numbers. With `normalized`, 65535 means 1.
pub fn GltfWriter.shorts(mut w: GltfWriter, kind: str, values: [u16], normalized: bool) -> u64

/// Stores unsigned 8-bit numbers. With `normalized`, 255 means 1.
pub fn GltfWriter.octets(mut w: GltfWriter, kind: str, values: [u8], normalized: bool) -> u64

/// The JSON, with the binary data at `uri`. An empty `uri` leaves it out, as inside a GLB file.
pub fn GltfWriter.json(w: GltfWriter, uri: str) -> str

/// The binary data, for a file beside the JSON.
pub fn GltfWriter.bin(w: GltfWriter) -> Vec<u8>

/// The file as text, with the binary data in it as base64.
pub fn GltfWriter.gltf(w: GltfWriter) -> Vec<u8>

/// The file as GLB.
pub fn GltfWriter.glb(w: GltfWriter) -> Vec<u8>

/// Generated geometry for benchmarks and demos: a wavy sheet of `across` by `down` squares as a GLB file, with two triangles per square.
/// `tangents` stores them in the file. Without them the reader has to work them out.
pub fn wavy_glb(across: u64, down: u64, tangents: bool) -> Vec<u8>
```

## `ground_canonical.blood`: Durable page cores

```blood
/// A durable core has the 129 by 129 shared heights and 128 by 128 owned cells, never a halo.
pub const GROUND_CANONICAL_BYTES: u64 = 64 + 129 * 129 * 4 + 128 * 128 * 7

/// A validated canonical core. Coarse cores cache the already checked reduction; their halos are derived too.
pub struct GroundCanonical {
    pub key: GroundKey
    // private state
}

/// Copies only a page's owned heights and cells into its durable representation.
pub fn GroundPage.canonical(page: GroundPage, build: GroundBuild) -> Vec<u8> fails { BadGround }

/// Validates the exact core size, source and values before taking ownership.
pub fn GroundCanonical.read(move bytes: Vec<u8>, build: GroundBuild) -> GroundCanonical fails { BadGround }

/// Reconstructs every halo sample from canonical neighbours, then checks the exact published page identity.
/// Missing cores mean the immutable asset still owns those samples. Supply all overridden neighbours in the 3 by 3 ring.
pub fn GroundPage.from_overlay(base: GroundPage, build: GroundBuild, cores: [GroundCanonical], entry: sack.OverlayEntry) -> GroundPage fails { BadGround }
```

## `ground_page.blood`: Read-only ground pages

```blood
/// Cells on one side of a ground page. The outer cell and height rings belong to its neighbours.
pub const PAGE_CELLS: u32 = 128

/// Bytes in a version-one ground page, including its 64-byte header and one-cell halo.
pub const GROUND_PAGE_BYTES: u64 = 187008

/// A page's coordinates at one level. Level zero has the finest heights; each parent doubles spacing.
@derive(Copy, Eq, Hash, Show, sack.Saved)
pub struct GroundKey { pub level: u32 = 0, pub x: i32 = 0, pub z: i32 = 0 }

/// The dimensions of a page source. Fine pages per side are a power of two from 1 through 128.
@derive(Copy, Eq, Show, sack.Saved)
pub struct GroundBuild { pub pages: u32 = 8, pub spacing: f32 = 1.0 }

/// Why a ground page or index was refused. `at` is its path or page key.
@derive(Eq, Show, sack.Saved)
pub struct BadGround { pub at: str, pub why: str }

/// The complete diagnostic, including the source that needs correction.
pub fn BadGround.text(e: BadGround) -> str

/// The file name of a page within the folder of its index.
pub fn GroundKey.path(k: GroundKey) -> str

/// Levels in this source, including the root. Refuses dimensions before any allocation.
pub fn GroundBuild.levels(p: GroundBuild) -> u32 fails { BadGround }

/// Whether this key belongs to the source.
pub fn GroundBuild.contains(p: GroundBuild, k: GroundKey) -> bool

/// Fine or coarse cell spacing, in metres.
pub fn GroundBuild.step(p: GroundBuild, k: GroundKey) -> f32

/// A height and a cell's material and hole count, as an offline source supplies them.
/// At level zero `open` is 0 or 1. At level L it counts open finest cells in the 2^L square.
@derive(Copy, Eq, Show)
pub struct GroundValue { pub height: f32 = 0.0, pub open: u16 = 0, pub paint: u8 = 0, pub weights: u32 = 0 }

/// A complete, validated page. Its packed bytes are owned; drawing and physics may borrow samples.
pub struct GroundPage {
    // Derived from the validated payload, so saves and immutable files keep their existing format.
    pub key: GroundKey
    pub spacing: f32
    pub low: f32
    pub high: f32
    pub error: f32
    // private state
}

/// Generates one page, including its halo. The callback takes fine-grid coordinates, clamped to the source.
/// For coarse pages its cell values must already summarize the covered finest cells; `sack terrain` builds these from children.
pub fn GroundPage.generate(p: GroundBuild, key: GroundKey, sample: (i32, i32) -> GroundValue) -> GroundPage fails { BadGround }

/// Validates the complete wire bytes before taking ownership. The expected key and source prevent misplaced pages.
pub fn GroundPage.read(move bytes: Vec<u8>, p: GroundBuild, key: GroundKey) -> GroundPage fails { BadGround }

/// The complete wire bytes, without copying them.
pub fn GroundPage.bytes(p: GroundPage) -> [u8]

/// Whether any coarse cell mixes solid and open finest cells, including the halo. Cached at validation.
pub fn GroundPage.has_mixed_cells(p: GroundPage) -> bool

/// The checksum of the complete file, including its header.
pub fn GroundPage.checksum(p: GroundPage) -> u64

/// One height, including the halo at -1 and 129. Refuses an out-of-page query by name.
pub fn GroundPage.at(p: GroundPage, x: i32, z: i32) -> f32 fails { BadGround }

/// One cell's count and materials, including the halo at -1 and 128.
pub fn GroundPage.cell(p: GroundPage, x: i32, z: i32) -> GroundValue fails { BadGround }

/// Sets conservative bounds and an error measured by the offline builder. Keeps the payload unchanged.
pub fn GroundPage.bounded(p: GroundPage, low: f32, high: f32, error: f32) -> GroundPage fails { BadGround }

/// Builds a parent from at most sixteen child pages, including its halo neighbours. Fine samples remain exact;
/// open-cell counts add, weights average, and error bounds include each child's accumulated error.
pub fn GroundPage.parent(plan: GroundBuild, key: GroundKey, children: [GroundPage]) -> GroundPage fails { BadGround }

/// The same fixed diagonal as Terrain.height and the ground shader, in local cell coordinates.
pub fn GroundPage.height(p: GroundPage, x: f32, z: f32) -> f32

/// One page's immutable identity and conservative bounds in a ground index.
@derive(Copy, Eq, Show, sack.Saved)
pub struct GroundEntry { pub key: GroundKey, pub low: f32, pub high: f32, pub error: f32, pub sum: u64 }

/// Immutable page file name. A changed build cannot answer an older request at the same path.
pub fn GroundEntry.path(e: GroundEntry) -> str

/// A checked directory of all page files, without their heights or materials.
pub struct GroundIndex {
    pub build: GroundBuild
    // private state
}

/// An empty directory, filled in level, row and column order by an offline builder.
pub fn GroundIndex.new(build: GroundBuild) -> GroundIndex fails { BadGround }

/// All entries as borrowed metadata, in level, row and column order.
pub fn GroundIndex.entries(i: GroundIndex) -> [GroundEntry]

/// Metadata of one key, found directly without scanning the world.
pub fn GroundIndex.entry(i: GroundIndex, key: GroundKey) -> Option<GroundEntry>

/// Adds a page's metadata in canonical order, refusing duplicates and incomplete directories.
pub fn GroundIndex.add(mut i: GroundIndex, p: GroundPage) fails { BadGround }

/// Encodes a complete index with a checksum of its entry table.
pub fn GroundIndex.bytes(i: GroundIndex) -> Vec<u8> fails { BadGround }

/// Reads and validates the entire small directory before allocating entries.
pub fn GroundIndex.read(bytes: [u8]) -> GroundIndex fails { BadGround }

/// Checks a page's immutable bytes and bounds against its directory entry.
pub fn GroundIndex.accepts(i: GroundIndex, p: GroundPage) -> bool
```

## `ground_revision.blood`: Incremental wire-page edits

```blood
/// Inclusive local sample coordinates. Heights include -1 through 129; cells end at 128.
/// The rectangle must cover every changed height and cell, including copied halo strips.
@derive(Copy, Eq)
pub struct GroundRect { pub left: i32 = -1, pub top: i32 = -1, pub right: i32 = 129, pub bottom: i32 = 129 }

/// Lazy, derived 8 by 8 block reductions for one page. Discarding this cache changes no wire bytes.
/// Keep it beside the edited page; its checksum automatically detects replacement or restore.
pub struct GroundReduction {
    // private state
}

/// An empty reduction cache, with no allocation until a page is revised.
pub fn GroundReduction.new() -> GroundReduction

/// The complete checksum of the last revised page, or None before a page has used this cache.
pub fn GroundReduction.checksum(r: GroundReduction) -> Option<u64>

/// The bytes of its lists, including the reduction record. A full parent cache needs less than 16 KiB.
pub fn GroundReduction.bytes(r: GroundReduction) -> u64

/// Revises a finest page, copying unchanged bytes and validating only samples in `area`.
/// Coarser pages use `revised_parent` so their fine-detail error remains conservative.
/// The callback takes clamped finest-grid coordinates, just like `generate`; other samples must be unchanged.
/// Refusal changes neither the old page nor its reduction cache.
pub fn GroundPage.revised(p: GroundPage, mut reduction: GroundReduction, plan: GroundBuild, area: GroundRect, sample: (i32, i32) -> GroundValue) -> GroundPage fails { BadGround }

/// Revises only a parent's changed rectangle. Children are a row-major 4 by 4 borrowed halo grid,
/// beginning at (2*x-1,2*z-1); outside-world entries are None. No child payload is copied.
/// The rectangle must also cover changed fine detail when the parent's sampled heights stay equal.
pub fn GroundPage.revised_parent(p: GroundPage, mut reduction: GroundReduction, plan: GroundBuild, area: GroundRect, children: [Option<view GroundPage>]) -> GroundPage fails { BadGround }
```

## `link.blood`: How assets hang together: what a loaded one needs, and what changes with it

```blood
/// How `Assets.baked_files` bakes.
@derive(Copy)
pub struct BakeAll {
    /// Packs every picture in blocks, each in the format that its use asks for: BC7 for colours, BC5 for what
    /// materials read as normal maps, BC4 for what they read as occlusion alone.
    pub blocks: bool = false
    pub effort: bc.Effort = .Best
}

/// Every loaded asset as the file that a finished game reads. Models, pictures, sounds and sheets come in their
/// baked form, by the path where the store looks for it. Lists, materials, text and bytes come as they are, by
/// their own path. A tool loads what a game uses, writes these files, and the game needs no others.
///
/// It needs the pixels and vertices, so it does not go with `drop_uploaded`.
pub fn Assets.baked_files(a: Assets, how: BakeAll = BakeAll {}) -> Vec<File> requires !a.drop_uploaded
```

## `load.blood`: The way of one asset from a wish to a value: its files are asked for, compared, read and decoded

```blood
/// Hands over the bytes of a file the store wanted. They may be the source file or its baked form. An
/// answer that comes after a reload or an eviction is dropped, because a newer request took its place.
///
/// After a baked file the store asks for the files it was made from, to see whether it is still right.
/// Refuse those when they are not there.
pub fn Assets.supply(mut a: Assets, want: Want, move bytes: Vec<u8>)

/// Says that a wanted file cannot be read, and why.
pub fn Assets.refuse(mut a: Assets, want: Want, why: str)

/// One asset's work, taken out of the store. It is plain data, so a host can `run` it on another
/// thread and hand it back with `give_back`.
pub struct Work {
    // private state
}

/// Does everything that can be done without another file. Work on a model stops once when it is known how much memory the
/// rest takes. Give it back, and the store hands it out again when there is room.
pub fn Work.run(mut w: Work)

/// Takes the next asset that has work to do. Until it is given back the asset is waiting.
pub fn Assets.take_work(mut a: Assets) -> Option<Work>

/// Puts work back, done or not. Work on an asset that was asked for anew since is dropped, but give that back too: until then
/// it counts as memory that is taken.
pub fn Assets.give_back(mut a: Assets, move w: Work)

/// Does up to `budget` nanoseconds of loading and says how much it did. Call it once a frame, or let
/// `exchange` do it.
///
/// The nanoseconds are an estimate from the sizes of things, because the store has no clock. That
/// way a run repeats exactly. At least one step is done, however small the budget. The text of the
/// package names the files that have steps longer than a frame.
pub fn Assets.work(mut a: Assets, budget: u64) -> u64
```

## `plan.blood`: What a store plans for the graphics card, and what a renderer really takes from it

```blood
/// What the store really holds now, in bytes: loaded assets, files on their way, and the pixels and vertices that the
/// renderer has not taken yet. It depends on how fast the renderer is, so a game must not decide anything by it.
/// `Assets.memory` is what the store goes by.
pub fn Assets.held(a: Assets) -> u64
```

## `room.blood`: The room under `Assets.limit`: who gets it, and who makes way

```blood
/// The files to read, each once. Hand every one back through `supply` or `refuse`, now or in a
/// later frame. Under a `limit` it holds back what there is no room for.
pub fn Assets.take_wants(mut a: Assets) -> Vec<Want>

/// Where the memory of a store is, in bytes. It counts files, pictures, vertices and samples, and leaves out
/// names and lists, which are small.
@derive(Copy, Eq, Show)
pub struct Memory {
    /// Loaded assets.
    pub loaded: u64
    /// Files that were read, and what is made of them.
    pub loading: u64
    /// What the graphics card has of the assets, by the plan that `Assets.copy_step` describes. Room for an asset counts
    /// from the moment it is loaded, and until no frame that is on its way can read it any more.
    pub on_card: u64
    /// The most that all three took together so far. This is what stays under `limit`.
    pub most: u64
}

/// What the assets take now, and the most they took.
pub fn Assets.memory(a: Assets) -> Memory

/// About how many bytes the loaded assets take here, by the plan.
pub fn Assets.size(a: Assets) -> u64

/// Evicts assets until the rest take at most `limit` bytes, here and on the graphics card, those unused for
/// longest first. It spares what is in use, because the graphics card may still read it. Says how many
/// bytes it freed. With `Assets.limit` set the store calls it by itself.
pub fn Assets.trim(mut a: Assets, limit: u64) -> u64
```

## `solid.blood`: A loaded model as plain triangles, for whatever has to know where it is solid

```blood
/// All triangles of a model, each in the place of its node, as the picture shows them: the corners, and three numbers of
/// corners for each triangle. The physics makes ground of them, which a package that reads files does not know:
///
/// ```blood
/// let (points, corners) = model.triangles()
/// if space.add_triangles(points, corners) is .Some(shape) { .. phys3.Collider { shape } .. }
/// ```
///
/// Lengths are those of the file, so the entity has a `Transform3.scale` of 1. What bends with a skeleton is left out, and so are
/// lines and points.
pub fn Model.triangles(m: Model) -> (Vec<math.Vec3>, Vec<u32>)
```
