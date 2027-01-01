# API of `vgeo`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Virtualized geometry on the GPU: scenes of hundreds of millions of triangles, drawn with as much detail as the screen can show. The comment in [`package.blood`](package.blood) says how to begin. These are the 30 types and 85
functions of the package, in the namespace `vgeo`.

| File | What it holds |
|---|---|
| `camera` | Cameras: what a pass draws for, and how the GPU reads it |
| `clustered` | Clusters in the frame of `engine/render`: models of very many triangles, drawn with as much detail as the picture can show, under all the light that other models have |
| `geometry` | The scene in GPU memory |
| `mips` | Smaller copies of a texture |
| `passes` | The passes as plain functions |
| `renderer` | Everything together: a scene, its geometry on the GPU, and one camera that draws it |
| `residency` | Which pages of geometry are in GPU memory |
| `scene` | What there is to draw: models, copies of them, and materials |
| `shaders` | `shaders` |
| `surface` | The surface under every pixel, rebuilt from the visibility buffer, and pictures that explain it |
| `world` | Drawing what a world holds |

## `camera.blood`: Cameras: what a pass draws for, and how the GPU reads it

```blood
/// How distance becomes depth.
@derive(Copy)
pub enum Depth {
    /// 1 at the near plane, `near / distance` beyond it, and 0 at infinity. A main camera uses it
    /// with a target cleared to 0 and `gpu.Compare.GreaterEqual`.
    Reversed
    /// 0 at `near` and 1 at `far`. A shadow map uses it with a target cleared to 1 and
    /// `gpu.Compare.LessEqual`.
    Forward { near: f32, far: f32 }
}

/// A camera and the picture it is for.
@derive(Copy)
pub struct Camera {
    pub view: clusters.View
    pub width: u32
    pub height: u32
    pub depth: Depth = Depth.Reversed
    /// Moves the picture by a part of a pixel, right and down. Antialiasing over time uses it.
    pub jitter: math.Vec2 = math.Vec2.ZERO
}

/// A camera at `eye` that looks at `target`, with `Y` up.
pub fn Camera.looking(eye: math.Vec3, target: math.Vec3, lens: clusters.Lens = clusters.Lens {}) -> Camera

/// What a square shadow map of a sun covers.
@derive(Copy)
pub struct Sunlit {
    pub center: math.Vec3 = math.Vec3.ZERO
    /// Everything this close to `center` gets a shadow.
    pub radius: f32 = 20.0
    /// Texels along a side.
    pub size: u32 = 2048
    /// How far before the lit part things still cast a shadow into it.
    pub reach: f32 = 200.0
    /// The most texels that a drawn surface may be off.
    pub threshold: f32 = 1.0
}

/// The camera of a sun that shines along `toward`, for a shadow map.
pub fn Camera.sun(toward: math.Vec3, lit: Sunlit = Sunlit {}) -> Camera

/// The matrix from the world to clip space, without the jitter. A pass that draws other things into
/// the same picture needs it.
pub fn Camera.to_clip(c: Camera) -> math.Mat4
```

## `clustered.blood`: Clusters in the frame of `engine/render`: models of very many triangles, drawn with as much detail as the picture can show, under all the light that other models have

```blood
/// The finer form of a model out of a packed mesh. Material `i` of the mesh has to be part `i` of the model, and all these parts come
/// first. `error` says how far the parts are off from the mesh, in metres. `normal_maps` says which parts have tangents; absent means all do.
pub fn to_dense(move p: clusters.Packed, parts: u64, error: f32, distance: Option<f32> = .None, normal_maps: [bool] = []) -> render.Dense
pub layer Clustered: render.Passes, render.Prepares needs { render.Passes, render.Prepares, gpu.Driver }
```

## `geometry.blood`: The scene in GPU memory

```blood
/// The buffers that hold a scene.
pub struct Geometry {
    pub records: gpu.Buffer
    pub nodes: gpu.Buffer
    pub models: gpu.Buffer
    /// The slot of each page, then for each cluster the page with its finer clusters and whether it has
    /// holes, then for each
    /// cluster the cone that holds until it blends.
    pub paging: gpu.Buffer
    pub instances: gpu.Buffer
    pub materials: gpu.Buffer
    /// The joints of all copies, twice: those of this frame and those of the last one.
    pub joints: gpu.Buffer
    /// The pool of pages.
    pub pages: gpu.Buffer
    pub residency: Residency
    /// How many texture sets the materials name, and those with cut-out materials.
    pub sets: u32
    pub cut_sets: Vec<u32>
    /// Whether joints bend some mesh of the scene.
    pub bends: bool
    // private state
}

/// Makes the pool. The other buffers follow when there is a scene.
pub fn Geometry.open(mut device: gpu.Gpu, pool_bytes: u32, page_bytes_per_frame: u32) -> Geometry needs { gpu.Driver } fails { gpu.Error }

/// Brings the GPU up to date with the scene: new models and materials, copies that moved, and the
/// pages that `requests` asks for. Call it once per frame, before the passes. `requests` has one
/// word per page, as `Renderer.read_requests` reads them, or none when nothing was read. A scene that
/// fits in the pool needs no requests. It loads by itself over the first frames.
pub fn Geometry.update(mut g: Geometry, mut device: gpu.Gpu, mut c: gpu.Commands, mut staging: gpu.Staging, mut s: Scene, requests: [u32]) needs { gpu.Driver } fails { gpu.Error }

/// Whether the pool has room for every page of the scene.
pub fn Geometry.holds_all(g: Geometry, s: Scene) -> bool

/// Whether the scene has changed since the last `update`.
pub fn Geometry.is_behind(g: Geometry, s: Scene) -> bool

/// Copies every page that fits into the pool now, whatever is asked for. Tools and tests use it.
pub fn Geometry.load_everything(mut g: Geometry, mut device: gpu.Gpu, mut c: gpu.Commands, mut staging: gpu.Staging, mut s: Scene) needs { gpu.Driver } fails { gpu.Error }
```

## `mips.blood`: Smaller copies of a texture

```blood
/// Every mip of a square `Rgba8` picture whose side is a power of two, the picture itself first.
pub fn mips(pixels: Vec<u8>, side: u32) -> Vec<Vec<u8>> requires pixels.len() == side.to_u64() * side.to_u64() * 4

/// The same for a texture with holes. Plain means make leaves thinner in every mip, until a far tree
/// is bare. So the alpha of each mip is scaled until as much of it passes the cutoff as in the
/// picture itself (Castano, "Computing alpha mipmaps", 2010).
pub fn mips_with_holes(pixels: Vec<u8>, side: u32, cutoff: f32) -> Vec<Vec<u8>> requires pixels.len() == side.to_u64() * side.to_u64() * 4
```

## `passes.blood`: The passes as plain functions

```blood
/// How long the lists of a view are. A list that is too short never makes a hole: the frame falls
/// back to the root clusters, and the next frames ask for less detail until everything fits.
/// `Report.wanted` says how long they should have been.
@derive(Copy, Eq, Show)
pub struct Capacity {
    /// Clusters that one frame can draw. Each takes 16 bytes.
    pub clusters: u32 = 262144
    /// Clusters with cut-out materials that one frame can draw. Leaves cannot join like the triangles
    /// of a wall, so there are more of them.
    pub cutouts: u32 = 524288
    /// Entries of up to 32 clusters that wait for their test. At most 2097120.
    pub chunks: u32 = 262144
    /// Entries of up to 8 search nodes. At most 8388480.
    pub ranges: u32 = 131072
}

/// Every shader of this package, ready to run.
pub struct Kernels {
    clear: gpu.ComputePipeline
    reset: gpu.ComputePipeline
    views: gpu.ComputePipeline
    walk: gpu.ComputePipeline
    pick: gpu.ComputePipeline
    /// Those named `bent` are for scenes with joints. The others are faster.
    pick_bent: gpu.ComputePipeline
    settle: gpu.ComputePipeline
    roots: gpu.ComputePipeline
    pyramid_first: gpu.ComputePipeline
    pyramid_next: gpu.ComputePipeline
    sort: gpu.ComputePipeline
    sort_clear: gpu.ComputePipeline
    resolve: gpu.ComputePipeline
    resolve_bent: gpu.ComputePipeline
    colors: gpu.ComputePipeline
    visibility: gpu.Pipeline
    visibility_bent: gpu.Pipeline
    shadow: gpu.Pipeline
    shadow_bent: gpu.Pipeline
    cut: gpu.Pipeline
    cut_shadow: gpu.Pipeline
    point: gpu.Sampler
}

/// Builds the pipelines. It takes a moment, so do it while loading.
pub fn Kernels.open(mut device: gpu.Gpu) -> Kernels needs { gpu.Driver } fails { gpu.Error }

/// The lists of one view. A camera has one, and each shadow map has one of its own.
pub struct Lists {
    /// The camera in the space of each instance, and the matrices.
    pub inside: gpu.Buffer
    pub work: gpu.Buffer
    /// Counters, and the pages that the view asks for.
    pub tally: gpu.Buffer
    /// A copy of the first counters, for the GPU to read how much to do.
    pub args: gpu.Buffer
    /// The chosen clusters. Entry `i` has the number `i` in the visibility buffer.
    pub visible: gpu.Buffer
    /// The farthest depth of every square of the picture. See `clusters.DepthPyramid`.
    pub pyramid: gpu.Buffer
    /// The tiles of the picture by texture set, and how many each set has.
    pub tiles: gpu.Buffer
    pub tile_args: gpu.Buffer
    pub capacity: Capacity
    // private state
}

/// Makes the lists for pictures of up to `width` by `height`.
pub fn Lists.open(mut device: gpu.Gpu, width: u32, height: u32, capacity: Capacity = Capacity {}) -> Lists needs { gpu.Driver } fails { gpu.Error }

/// One frame of one view: the uniform block that every pass reads. Make it with `Lists.frame`.
pub struct Frame {
    // private state
}

/// What a frame does besides choosing clusters.
@derive(Copy)
pub struct FrameOptions {
    /// The camera of the last frame. Motion is measured from it.
    pub before: Option<Camera> = .None
    /// The depth pyramid holds the last frame. The clusters it did not hide are drawn first, and the
    /// others wait for the late half.
    pub history: bool = false
    /// Chooses the clusters that this camera needs and not the one that draws. A tool holds it still
    /// and flies around to see what is drawn. It cannot be combined with `history`.
    pub choose_for: Option<Camera> = .None
    /// Forgets the requests for pages, because they have been read.
    pub clear_requests: bool = false
    /// Counts the nodes and clusters that are tested. It costs a little time.
    pub count_work: bool = false
    /// One bit for each player who looks. A copy that is hidden from one of them is not drawn.
    pub who: u32 = 0
    /// The view is one of several maps of the sun for the camera `choose_for`, and these are the finer ones among them.
    pub finer: Option<FinerMaps> = .None
}

/// What the finer maps of a sun show, as this map sees it. All of them look the same way.
@derive(Copy)
pub struct FinerMaps {
    pub count: u32 = 0
    /// The middle of each to the right and up, half its side without the rim that a filter reads, and how far it goes along the light,
    /// in metres.
    pub maps: [[f32; 4]; 3] = [[0.0; 4]; 3]
}

/// Gets the lists ready for a frame of `camera`.
pub fn Lists.frame(mut l: Lists, mut device: gpu.Gpu, mut c: gpu.Commands, mut staging: gpu.Staging, g: Geometry, s: Scene, camera: Camera, how: FrameOptions = FrameOptions {}) -> Frame needs { gpu.Driver } fails { gpu.Error }

/// Empties the counters and puts the camera into the space of every instance.
pub fn begin(k: Kernels, l: Lists, g: Geometry, f: Frame, mut c: gpu.Commands) needs { gpu.Driver }

/// The two halves of a frame. The early one takes what the last frame saw, and the late one what the
/// early one hid by mistake. A view without a last frame has only the early half.
@derive(Copy, Eq, Show)
pub enum Half { Early, Late }

/// Chooses clusters. Afterwards `draw` draws them. The late half needs the pyramid of this frame.
pub fn select(k: Kernels, l: Lists, g: Geometry, f: Frame, mut c: gpu.Commands, half: Half) needs { gpu.Driver }

/// Draws what `select` chose, into a pass with one `R32Uint` target and a reversed depth. `sets` has
/// the textures of the materials, for the holes of cut-out ones.
pub fn draw(k: Kernels, l: Lists, g: Geometry, mut c: gpu.Commands, mut pass: gpu.RenderPass, sets: [Textures], half: Half) needs { gpu.Driver }

/// Draws what `select` chose into a shadow map: a pass with only a depth target.
pub fn draw_shadow(k: Kernels, l: Lists, g: Geometry, mut c: gpu.Commands, mut pass: gpu.RenderPass, sets: [Textures]) needs { gpu.Driver }

/// Builds the depth pyramid from a depth texture of the frame's size.
pub fn build_pyramid(k: Kernels, l: Lists, f: Frame, mut c: gpu.Commands, depth: gpu.Texture) needs { gpu.Driver }

/// What the GPU counted in a frame. Reading it waits for the GPU.
@derive(Copy, Eq, Show)
pub struct Report {
    /// Clusters drawn in both halves, and in the late one alone.
    pub clusters: u32
    pub late: u32
    /// Those with cut-out materials.
    pub cutouts: u32
    /// How many times coarser than asked the clusters are, because a list was almost full.
    pub pressure: f32
    /// Whether this frame fell back to the root clusters.
    pub coarse: bool
    /// Frames that did so since the lists were made.
    pub coarse_frames: u32
    /// How long the lists had to be for this frame. When one of them was too short, the frame stopped
    /// looking, and then the numbers are the least that it needs.
    pub wanted: Capacity
    /// With `count_work`: nodes and clusters that were tested, and clusters of the cut that were
    /// outside the picture, turned away, or hidden.
    pub nodes: u32
    pub tested: u32
    pub outside: u32
    pub turned: u32
    pub hidden: u32
}

/// Reads the counts of the last submitted frame.
pub fn Lists.report(l: Lists, device: gpu.Gpu) -> Report needs { gpu.Driver } fails { gpu.Error }

/// Reads which clusters the last submitted frame chose: first those without cut-out materials, in the
/// order of the visibility buffer.
pub fn Lists.chosen(l: Lists, device: gpu.Gpu) -> Vec<Chosen> needs { gpu.Driver } fails { gpu.Error }
```

## `renderer.blood`: Everything together: a scene, its geometry on the GPU, and one camera that draws it

```blood
/// How to open a renderer.
@derive(Copy)
pub struct Options {
    pub width: u32 = 1920
    pub height: u32 = 1080
    /// GPU memory for pages of geometry. More is loaded only as others leave.
    pub pool_bytes: u32 = 268435456
    /// Bytes of pages that one frame may copy.
    pub page_bytes_per_frame: u32 = 8388608
    /// How many frames ahead of a moving camera pages load. 0 loads only what the picture needs now.
    pub look_ahead: u32 = 60
    /// `draw` never asks for pages by itself, and the game calls `read_requests`. For tests that have
    /// to know when something loads.
    pub by_hand: bool = false
    pub capacity: Capacity = Capacity {}
}

/// Draws a scene of clustered models for one camera. Finish it with `close`.
pub linear struct Renderer {
    /// What there is to draw. Change it at any time between two frames.
    pub scene: Scene
    pub geometry: Geometry
    /// Memory for this frame's uploads.
    pub staging: gpu.Staging
    pub kernels: Kernels
    pub lists: Lists
    /// The visibility buffer. A pixel holds `(entry + 1) * 128 + triangle`, and 0 where nothing is.
    pub ids: gpu.Texture
    /// Reversed depth: `near / distance`, and 0 where nothing is.
    pub depth: gpu.Texture
    pub surface: Surface
    /// The textures of the materials. Set 0 is one white texel until a game replaces it.
    pub sets: Vec<Textures>
    /// Hides nothing behind other things. Tests compare with it.
    pub draw_hidden: bool = false
    pub count_work: bool = false
    /// Draws the clusters that another camera needs. Set it to the camera of a moment, then fly around
    /// to see what was drawn there. Nothing is hidden behind other things meanwhile.
    pub choose_for: Option<Camera> = .None
    // private state
}

/// Opens a renderer.
pub fn Renderer.open(mut device: gpu.Gpu, how: Options = Options {}) -> Renderer needs { gpu.Driver } fails { gpu.Error }

/// Frees what `Gpu.close` does not. A game that kept this while the graphics card was lost closes it with the GPU that
/// it has now, and opens another one there.
pub fn Renderer.close(move r: Renderer, device: gpu.Gpu) needs { gpu.Driver }

/// Adds the textures for some materials and returns their number for `MaterialSpec.set`.
pub fn Renderer.add_textures(mut r: Renderer, t: Textures) -> u32 fails { gpu.Error }

/// Fills `ids`, `depth` and `surface` with the scene as `camera` sees it. Light `surface` afterwards.
pub fn Renderer.draw(mut r: Renderer, mut device: gpu.Gpu, mut c: gpu.Commands, camera: Camera) -> Frame needs { gpu.Driver } fails { gpu.Error }

/// Draws a debug picture of the frame that `draw` returned.
pub fn Renderer.paint(r: Renderer, mut c: gpu.Commands, f: Frame, by: Colors, to: gpu.Texture) needs { gpu.Driver }

/// A square shadow map and the lists of its view.
pub struct ShadowMap {
    /// 0 at the near side and 1 at the far side.
    pub depth: gpu.Texture
    pub lists: Lists
}

/// Makes a shadow map of `size` by `size` texels. Its lists have room for half the clusters of a
/// camera, and for as many with cut-out materials, unless `capacity` says otherwise.
pub fn ShadowMap.open(mut device: gpu.Gpu, size: u32, capacity: Capacity = Capacity { clusters: 131072, chunks: 131072, ranges: 65536 }) -> ShadowMap needs { gpu.Driver } fails { gpu.Error }

/// Draws the scene into a shadow map, with the detail that the map can show. `sun` can be any
/// camera with a forward depth, such as `Camera.sun`. Call it after `draw`, which loads the scene.
pub fn Renderer.draw_shadow(mut r: Renderer, mut device: gpu.Gpu, mut c: gpu.Commands, mut map: ShadowMap, sun: Camera) needs { gpu.Driver } fails { gpu.Error }

/// Whether the loaded pages obey the rules that keep the surface whole. Tests ask.
pub fn Renderer.is_sound(r: Renderer) -> bool

/// Reads which pages the last frames asked for. The next `draw` loads them. It waits for the GPU, so
/// call it every few frames and not in each. `draw` does it by itself unless `Options.by_hand` is set.
pub fn Renderer.read_requests(mut r: Renderer, device: gpu.Gpu) needs { gpu.Driver } fails { gpu.Error }

/// How many pages the last requests asked for that were not loaded then.
pub fn Renderer.missing_pages(r: Renderer) -> u64

/// `Options.page_bytes_per_frame`.
pub fn Renderer.page_bytes_per_frame(r: Renderer) -> u64

/// Loads every page that fits, at once. Tools and tests use it.
pub fn Renderer.load_everything(mut r: Renderer, mut device: gpu.Gpu) needs { gpu.Driver } fails { gpu.Error }
```

## `residency.blood`: Which pages of geometry are in GPU memory

```blood
/// Pages in slots of a pool.
pub struct Residency {
    /// For each page, its slot, or `clusters.NONE`.
    pub slot_of: Vec<u32>
    pub counts: Traffic
    // private state
}

/// What streaming did, since the start.
@derive(Copy, Eq, Show)
pub struct Traffic {
    pub loaded: u64 = 0
    pub evicted: u64 = 0
    /// Pages that were asked for and found no slot.
    pub refused: u64 = 0
}

/// A page to copy into a slot.
@derive(Copy, Eq, Show)
pub struct Load { pub page: u32, pub slot: u32 }

/// An empty pool. `pinned` pages come first and stay.
pub fn Residency.new(pages: u64, slots: u64, pinned: [u32]) -> Residency fails { gpu.Error }

/// Whether each page is loaded.
pub fn Residency.loaded(r: Residency) -> Vec<bool>

/// Whether as many pages are loaded as there are.
pub fn Residency.is_full_of(r: Residency, pages: u64) -> bool

/// Decides what to load for a list of requests, one word per page: 0 for nothing, 1 for a page that
/// was drawn, and for a page that was missed the bits of a float that says how much. At most `most`
/// pages load at once, and a call without requests goes on with the rest of the last ones. The
/// caller copies the pages before the next draw.
pub fn Residency.plan(mut r: Residency, needs: Vec<Vec<u32>>, requests: [u32], most: u64) -> Vec<Load>

/// Whether the three rules hold. Tests ask this after every step.
pub fn Residency.is_sound(r: Residency, needs: Vec<Vec<u32>>) -> bool

/// Makes room in the books for pages that were added to the scene. What is loaded stays.
pub fn Residency.grow(mut r: Residency, pages: u64, pinned: [u32]) fails { gpu.Error }
```

## `scene.blood`: What there is to draw: models, copies of them, and materials

```blood
/// A mesh that `Scene.add` took in.
@derive(Copy, Eq, Show)
pub struct Model {
    // private state
}

/// One copy of a model in the scene. It goes stale when it is removed.
@derive(Copy, Eq, Show)
pub struct Instance {
    // private state
}

/// A material that `Scene.material` took in.
@derive(Copy, Eq, Show)
pub struct Material {
    // private state
}

/// What a surface is made of. Colours are linear.
@derive(Copy)
pub struct MaterialSpec {
    pub color: math.Vec3 = math.Vec3 { x: 0.8, y: 0.8, z: 0.8 }
    pub metallic: f32 = 0.0
    pub roughness: f32 = 0.8
    pub emissive: math.Vec3 = math.Vec3.ZERO
    /// Layers of the texture arrays that the resolve gets. `.None` uses the numbers above alone.
    pub color_layer: Option<u32> = .None
    pub normal_layer: Option<u32> = .None
    /// Occlusion, roughness and metallic in red, green and blue.
    pub packed_layer: Option<u32> = .None
    pub emissive_layer: Option<u32> = .None
    pub normal_scale: f32 = 1.0
    pub uv_scale: math.Vec2 = math.Vec2.ONE
    pub uv_offset: math.Vec2 = math.Vec2.ZERO
    /// The texture set that the layers count in, see `Renderer.add_textures`.
    pub set: u32 = 0
    /// Makes holes where the alpha of the colour texture is below this, for leaves and fences. Such a
    /// surface shows both sides. 0.5 is a good start.
    pub cutoff: Option<f32> = .None
    /// Turns the normal around where the back of a cut-out surface shows, as a fence needs. Leaves
    /// whose normals point out of the tree look softer without it.
    pub turn_backs: bool = true
}

/// How a copy differs from its model.
@derive(Copy)
pub struct Look {
    /// Replaces the materials of the mesh.
    pub material: Option<Material> = .None
    /// Multiplies the colour.
    pub tint: math.Vec3 = math.Vec3.ONE
    /// A number that stays with this copy for its whole life. Effects that remember the last frame
    /// use it. 0 lets the scene choose.
    pub key: u64 = 0
}

/// Everything there is to draw.
pub struct Scene {
    // private state
}

/// An empty scene. A `Renderer` brings one of its own.
pub fn Scene.new() -> Scene

/// Adds a material.
pub fn Scene.material(mut s: Scene, spec: MaterialSpec = MaterialSpec {}) -> Material

/// Adds a mesh that `clusters.pack` packed. Material `i` of the mesh becomes `materials[i]`. A
/// material without an entry in the list looks grey.
pub fn Scene.add(mut s: Scene, move p: clusters.Packed, materials: [Material] = []) -> Model fails { gpu.Error }

/// Puts a copy of a model in the scene.
pub fn Scene.place(mut s: Scene, m: Model, at: clusters.Placement, look: Look = Look {}) -> Instance fails { gpu.Error }

/// Bends a copy: one matrix per joint of its mesh, each from the mesh at rest to the pose. The
/// picture then holds how far each of its pixels moved. A copy keeps its pose until the next call.
pub fn Scene.pose(mut s: Scene, i: Instance, joints: [clusters.Joint]) fails { gpu.Error }

/// Moves a copy. The picture then holds how far each of its pixels moved.
pub fn Scene.move_to(mut s: Scene, i: Instance, at: clusters.Placement) fails { gpu.Error }

/// Shows a copy or hides it.
pub fn Scene.show(mut s: Scene, i: Instance, shown: bool) fails { gpu.Error }

/// Takes a copy out of the scene.
pub fn Scene.remove(mut s: Scene, i: Instance) fails { gpu.Error }

/// Counts of a scene.
@derive(Copy, Eq, Show)
pub struct Census {
    pub models: u64
    pub copies: u64
    pub clusters: u64
    pub pages: u64
    /// Triangles of the source meshes, each mesh once.
    pub unique_triangles: u64
    /// Triangles of the source meshes over all copies that are shown.
    pub source_triangles: u64
}

/// Counts what the scene holds.
pub fn Scene.census(s: Scene) -> Census

/// The numbers of triangles and vertices in a cluster of the scene.
pub fn Scene.sizes(s: Scene, cluster: u32) -> (u64, u64)

/// One cluster of one copy, as a pass lists it.
@derive(Copy, Eq, Show)
pub struct Chosen {
    pub copy: u32
    pub cluster: u32
    /// How far it has blended into the coarser level, from 0 to 255.
    pub blend: u32 = 0
}

/// The clusters a view needs of the whole scene, chosen on the CPU: the reference for the GPU. It
/// asks every cluster in turn. `loaded` says which pages are in memory.
pub fn Scene.choose(s: Scene, v: clusters.View, loaded: Vec<bool>) -> Vec<Chosen>

/// The number of a model's first cluster in `Chosen.cluster`.
pub fn Scene.first_cluster(s: Scene, m: Model) -> u32

/// Where the materials of a model start in the material buffer.
pub fn Scene.first_material_of(s: Scene, m: Model) -> u32

/// The model of a copy.
pub fn Scene.model_of(s: Scene, i: Instance) -> Model fails { gpu.Error }

/// The root clusters of every copy that is shown: what a frame falls back to when a list is full.
pub fn Scene.root_clusters(s: Scene) -> Vec<Chosen>

/// `first_material_of` for every model, in the order they were added.
pub fn Scene.materials_by_model(s: Scene) -> Vec<u32>
```

## `shaders.blood`: `shaders`

```blood
/// `adopt_cs` of `shaders/adopt.slang`.
pub fn adopt_cs() -> gpu.Shader

/// `clear_cs` of `shaders/clear.slang`.
pub fn clear_cs() -> gpu.Shader

/// `colors_cs` of `shaders/colors.slang`.
pub fn colors_cs() -> gpu.Shader

/// `cut_vs` of `shaders/cut.slang`.
pub fn cut_vs() -> gpu.Shader

/// `cut_fs` of `shaders/cut.slang`.
pub fn cut_fs() -> gpu.Shader

/// `cut_shadow_fs` of `shaders/cut.slang`.
pub fn cut_shadow_fs() -> gpu.Shader

/// `pick_cs` of `shaders/pick.slang`.
pub fn pick_cs() -> gpu.Shader

/// `pick_bent_cs` of `shaders/pick.slang`.
pub fn pick_bent_cs() -> gpu.Shader

/// `pyramid_first_cs` of `shaders/pyramid_first.slang`.
pub fn pyramid_first_cs() -> gpu.Shader

/// `pyramid_next_cs` of `shaders/pyramid_next.slang`.
pub fn pyramid_next_cs() -> gpu.Shader

/// `cluster_vs` of `shaders/raster.slang`.
pub fn cluster_vs() -> gpu.Shader

/// `cluster_bent_vs` of `shaders/raster.slang`.
pub fn cluster_bent_vs() -> gpu.Shader

/// `cluster_fs` of `shaders/raster.slang`.
pub fn cluster_fs() -> gpu.Shader

/// `reset_cs` of `shaders/reset.slang`.
pub fn reset_cs() -> gpu.Shader

/// `resolve_cs` of `shaders/resolve.slang`.
pub fn resolve_cs() -> gpu.Shader

/// `resolve_bent_cs` of `shaders/resolve.slang`.
pub fn resolve_bent_cs() -> gpu.Shader

/// `roots_cs` of `shaders/roots.slang`.
pub fn roots_cs() -> gpu.Shader

/// `settle_cs` of `shaders/settle.slang`.
pub fn settle_cs() -> gpu.Shader

/// `shown_cs` of `shaders/shown.slang`.
pub fn shown_cs() -> gpu.Shader

/// `sort_cs` of `shaders/sort.slang`.
pub fn sort_cs() -> gpu.Shader

/// `sort_clear_cs` of `shaders/sort_clear.slang`.
pub fn sort_clear_cs() -> gpu.Shader

/// `views_cs` of `shaders/views.slang`.
pub fn views_cs() -> gpu.Shader

/// `walk_cs` of `shaders/walk.slang`.
pub fn walk_cs() -> gpu.Shader
```

## `surface.blood`: The surface under every pixel, rebuilt from the visibility buffer, and pictures that explain it

```blood
/// The surface buffers of the architecture document. Every later pass reads these and no geometry.
@derive(Copy)
pub struct Surface {
    /// Linear base colour, and metallic in alpha.
    pub g0: gpu.Texture
    /// The world normal on an unfolded octahedron, roughness, and occlusion from the material.
    pub g1: gpu.Texture
    /// Emitted light.
    pub g2: gpu.Texture
    /// Where the pixel was in the last frame minus where it is now, in parts of the picture, with the
    /// origin at the top left.
    pub motion: gpu.Texture
    /// 0 for everything this package draws. Effects raise it where history misleads.
    pub reactive: gpu.Texture
    /// A number of the copy and its material that stays from frame to frame. 0 where nothing is.
    pub key: gpu.Texture
}

/// Makes the surface buffers. Each can be sampled and drawn over, apart from `key`, which a compute
/// shader reads as a storage texture.
pub fn Surface.open(mut device: gpu.Gpu, width: u32, height: u32) -> Surface needs { gpu.Driver } fails { gpu.Error }

/// The textures of a set of materials, as arrays. A layer number in a `MaterialSpec` counts in these.
/// Materials with textures of another size go in another set.
@derive(Copy)
pub struct Textures {
    pub colors: gpu.Texture
    pub normals: gpu.Texture
    /// Occlusion, roughness and metallic in red, green and blue.
    pub mixes: gpu.Texture
    pub glows: gpu.Texture
    pub sampler: gpu.Sampler
}

/// One texel each, for materials without textures.
pub fn Textures.none(mut device: gpu.Gpu) -> Textures needs { gpu.Driver } fails { gpu.Error }

/// The most texture sets.
pub const MAX_SETS: u32 = 32

/// Fills the surface buffers from `ids`. With one texture set, one dispatch covers the picture. With
/// more, the tiles are sorted first, and each set gets a dispatch over the tiles that show it.
pub fn resolve(k: Kernels, l: Lists, g: Geometry, f: Frame, mut c: gpu.Commands, ids: gpu.Texture, sets: [Textures], to: Surface) needs { gpu.Driver }

/// What `paint` colours by.
@derive(Copy, Eq, Show)
pub enum Colors {
    /// Every cluster has a colour of its own.
    Clusters
    /// Blue is the source mesh. Green, yellow and red are ever coarser.
    Levels
    Triangles
    Copies
    /// Blue for clusters as they are, and orange for those that have almost become a coarser level.
    Blend
}

/// Draws a debug picture into an `Rgba8` texture that a compute shader may write.
pub fn paint(k: Kernels, l: Lists, g: Geometry, f: Frame, mut c: gpu.Commands, ids: gpu.Texture, from_: Surface, by: Colors, to: gpu.Texture) needs { gpu.Driver }
```

## `world.blood`: Drawing what a world holds

```blood
/// Remembers which copy of the scene stands for which entity.
pub struct Follower {
    // private state
}

/// A follower that has seen nothing yet.
pub fn Follower.new() -> Follower

/// Makes the copies of the scene equal to the components: new entities appear, moved ones move, and
/// dead ones leave. `Shown.model` counts in `models`. Copies that a game placed by hand stay.
pub fn Follower.sync(mut f: Follower, mut s: Scene, models: [Model], shown: sack.Store<clusters.Shown>) fails { gpu.Error }

/// The copy that stands for an entity, if it is shown.
pub fn Follower.copy_of(f: Follower, e: sack.Id) -> Option<Instance>
```
