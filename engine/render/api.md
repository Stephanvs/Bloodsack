# API of `render`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

The engine's renderer. The comment in [`package.blood`](package.blood) says how to begin. These are the 71 types and 248
functions of the package, in the namespace `render`.

| File | What it holds |
|---|---|
| `agree` | A test for layers: does each view keep its own past? |
| `arrive` | Models and images on their way to the GPU |
| `cards` | Flat pictures, bands and balls of fog in 3D space, ready for the GPU |
| `casters` | Bounds of solid things drawn by a layer, so their shadows have room and far maps know they are needed |
| `dense` | Models of so many triangles that a layer draws them in a way of its own: `engine/vgeo`, as clusters |
| `flat` | 2D drawing: images and parts of images, boxes with round corners, circles and text, in exactly the order they were added |
| `flat_light` | The light on flat things, between the scene that says it and the layer that works it out |
| `font` | A font drawn with strokes, made for this engine, covering printable ASCII |
| `frame` | The frame while it is drawn: what a pass may use, and short ways to do what most passes do |
| `glaze` | The optional sprite path |
| `glaze_reload` | A whole developer shader delivery |
| `kept` | State that a host keeps across separate provide scopes |
| `lamp_bodies` | A point lamp's small closed body does not stop that lamp |
| `lamps` | Which lamps reach which place of the view, for any pass that lights something: surfaces, fog, particles |
| `levels` | Simpler versions of a model |
| `loan` | What a game lends to a pass for one picture |
| `model` | Models as plain data |
| `passes` | The engine's own passes |
| `plan` | The plan of a frame: which passes run, in which order, and what each one reads and writes |
| `preparation` | The pipelines a game's provided layers can need, before play begins |
| `renderer` | The renderer: it turns a `sack.Scene` into a picture |
| `shaders` | `shaders` |
| `shapes` | Sparse shapes, shared by every copy of a model |
| `steps` | Which simpler version of its model each copy shows: a step, 0 for the whole model |
| `thin` | How a cut-out picture keeps its thickness in its smaller copies |
| `view` | Where the picture is seen from, and the parts of the view that the sun's shadow maps cover |
| `world` | The models, materials and lights of a frame in GPU buffers, and which of them each view shows |

## `agree.blood`: A test for layers: does each view keep its own past?

```blood
/// Whether all layers around the call are right for a picture with several views. The same camera looks twice, side by side, and both must
/// see what it sees alone. A layer that keeps something and forgets for whom gets it from the other view, and the pictures are not
/// the same. `.None` when they are.
///
/// ```blood
/// test "my fog is right for several views" {
/// provide { platform.Plain, MyFog } { assert render.views_agree(mut g, my_scene())? == .None }
/// }
/// ```
///
/// It needs a real card, because the simulated one draws nothing. `models` are those of the scene that the engine does not have.
pub fn views_agree(mut g: gpu.Gpu, scene: sack.Scene, models: [(str, Model)] = []) -> Option<str> needs { gpu.Driver, Passes } fails { gpu.Error }
```

## `arrive.blood`: Models and images on their way to the GPU

```blood
/// A model made ready for the GPU. That is the slow part of adding one and it needs no GPU, so a host does
/// it on another thread and hands the result to `Renderer.bring_model`.
///
/// ```
/// let ready = fox.pack("models/fox.glb")?      // anywhere
/// r.bring_model("models/fox.glb", move ready)  // where the renderer is
/// ```
pub struct Packed {
    // private state
}

/// Makes a model ready for the GPU, or says what is wrong with it. `name` is only for the message.
pub fn Model.pack(m: Model, name: str) -> Packed fails { gpu.Error }

/// A model that has just become whole, for a pass that works out light by itself. Its triangles are in its rest pose.
pub struct Whole {
    /// Its number, as `World.pieces_of` takes it.
    pub model: u64
    pub packed: Packed
    /// It was added at once, so whoever waits for it can wait a little longer.
    pub at_once: bool
}

/// What a material looks like from far away: its numbers, and the mean of its pictures.
@derive(Copy)
pub struct Mean {
    /// Linear colour, and the share of the surface that is there. Below 1 only where a picture leaves holes.
    pub color: [f32; 4] = [1.0; 4]
    pub metallic: f32 = 0.0
    pub roughness: f32 = 1.0
    /// What it gives off, as `Material.glow` says.
    pub glow: math.Vec3 = math.Vec3.ZERO
}

/// Parts of a packed model, each with one material. They stand in the order of `World.pieces_of`.
pub fn Packed.parts(p: Packed) -> u64

/// Triangles in a part.
pub fn Packed.triangles(p: Packed, part: u64) -> u64

/// Corner `i` of a part at rest, three for each triangle.
pub fn Packed.corner(p: Packed, part: u64, i: u64) -> math.Vec3

/// Reads a model back from the GPU, for a pass that was not there when it arrived. It waits for the GPU. Only the
/// triangles come back.
pub fn World.read_back(w: World, g: gpu.Gpu, model: u64) -> Packed needs { gpu.Driver } fails { gpu.Error }

/// Takes back a model that a pass had from `arrived`, once the pass is done with it. The host clears it away.
pub fn World.give_back(mut w: World, move p: Packed)

/// Copies a model to the GPU at once. `path` is what `sack.Model.path` says. The same path again replaces
/// it. A large model takes longer than a frame: `bring_model` spreads the work.
pub fn Renderer.add_model(mut r: Renderer, mut g: gpu.Gpu, path: str, m: Model) needs { gpu.Driver } fails { gpu.Error }

/// Copies an image to the GPU at once: four bytes a pixel, the top row first. `path` is what
/// `sack.Image.path` says.
pub fn Renderer.add_image(mut r: Renderer, mut g: gpu.Gpu, path: str, width: u32, height: u32, rgba: [u8]) needs { gpu.Driver } fails { gpu.Error }

/// Says that a model is on its way. Until it is there nothing is drawn for it, in place of a pink box.
pub fn Renderer.expect_model(mut r: Renderer, path: str)

/// Says that an image is on its way. Until it is there nothing is drawn for it.
pub fn Renderer.expect_image(mut r: Renderer, path: str)

/// Says that an expected model will not come. From now on pink boxes stand in for it.
pub fn Renderer.give_up_model(mut r: Renderer, path: str)

/// Whether it is expected, and nobody has brought it or given up on it.
pub fn Renderer.awaits(r: Renderer, path: str) -> bool

/// Whether it is on its way and cannot be shown yet: somebody has promised it, or it is still being copied. False for what
/// will not come, and while a new version of something takes the place of the one that shows.
pub fn Renderer.is_coming(r: Renderer, path: str) -> bool

/// Takes in a model that was made ready elsewhere. The next frames copy it, `copy_per_frame` bytes in
/// each, and it is drawn once it is whole.
pub fn Renderer.bring_model(mut r: Renderer, path: str, move p: Packed)

/// Takes in an image in the same way: four bytes a pixel, the top row first.
pub fn Renderer.bring_image(mut r: Renderer, path: str, width: u32, height: u32, move rgba: Vec<u8>) fails { gpu.Error }

/// The models that have been copied since the last call, now of no use. Freeing a large one takes longer
/// than a frame may, so a host lets another thread drop them. Without that they stay in memory.
pub fn Renderer.take_spent(mut r: Renderer) -> Vec<Packed>

/// How many models and images are still being copied.
pub fn Renderer.arriving(r: Renderer) -> u64

/// Copies this portion of arrived models and images without drawing or advancing picture history.
/// A host uses it behind loading, so the inventory can inspect the loaded pieces before choosing programs.
pub fn Renderer.upload(mut r: Renderer, mut g: gpu.Gpu, mut c: gpu.Commands) needs { gpu.Driver } fails { gpu.Error }
```

## `cards.blood`: Flat pictures, bands and balls of fog in 3D space, ready for the GPU

```blood
/// One frame of effects. What covers is drawn from far to near, and what only adds light comes last. Light behind a filter is drawn
/// before it, or the filter would not dim it.
pub struct Cards {
    /// How many of them have a number that is none. They are not drawn.
    broken: u32 = 0
    // private state
}

pub fn Cards.open(mut g: gpu.Gpu) -> Cards needs { gpu.Driver } fails { gpu.Error }
pub fn Cards.close(move x: Cards, g: gpu.Gpu) needs { gpu.Driver }

/// How many triangles' corners the bands have, for a pass that draws them itself.
pub fn Cards.band_corners(x: Cards) -> u32

/// How many balls of fog the pass `through` draws. They come first in `puff_buffer`.
pub fn Cards.puff_count(x: Cards) -> u32

/// 64 bytes a ball: its middle and how far it goes from there, its light and density, half its sides and how soft it is, and its turn.
pub fn Cards.puff_buffer(x: Cards) -> gpu.Buffer

/// The balls of fog within `reach` metres of `eye`, for a layer that shows them another way and sets `World.far_fog` to the same
/// reach. Sixteen numbers each, as in `puff_buffer`. Over the last fifth of the way they get thinner, and the pass `through` draws
/// what is missing there and all of those that are farther.
pub fn Cards.near_puffs(mut x: Cards, eye: math.Vec3, reach: f32) -> Vec<f32>
```

## `casters.blood`: Bounds of solid things drawn by a layer, so their shadows have room and far maps know they are needed

```blood
/// A world box around static geometry drawn outside the model lists. `mark` changes with its geometry.
/// A layer lists these in Plan.shadow_casters; their map looks appear in Frame.world.looks with canvas Own.
@derive(Copy, Eq)
pub struct ShadowCaster { pub min: math.Vec3, pub max: math.Vec3, pub mark: u64 }
```

## `dense.blood`: Models of so many triangles that a layer draws them in a way of its own: `engine/vgeo`, as clusters

```blood
/// The finer form of the first parts of a model. The renderer carries it and does not look inside.
pub struct Dense {
    pub lists: Vec<Vec<u32>>
    /// For how many parts of the model it stands. The others, such as panes of glass, stay with the renderer.
    pub parts: u64
    /// How far those parts are off from it, in metres of the model.
    pub error: f32 = 0.0
    /// The distance that points moved, without counting changed shading or texture places. Unknown uses `error` as a safe bound.
    pub distance: Option<f32> = .None
}

/// The finer forms that are here, each with the number of its model, in the order in which they came. One stays until its model goes.
pub fn World.dense_forms(w: World) -> [(u64, Dense)] from

/// Says that a layer has the finer form of this model and draws it from now on, in every frame in which it sets `Plan.draws_dense`.
pub fn World.takes_over(mut w: World, model: u64)

/// Gives every dense part back to ordinary drawing in the frame that is already gathered. A layer calls it when its memory does not fit.
/// Runs and their instances stay ready even while a layer draws their parts, so this needs no upload or allocation.
pub fn World.return_dense(mut w: World)

/// How far the parts of a model are off from its finer form, in metres of the model. 0 for a model without one.
pub fn World.rough_by(w: World, model: u64) -> f32

/// Where the copies of a model stand in `instances` and in `words`: the first, and how many.
pub fn World.copies_of(w: World, model: u64) -> (u64, u64)

/// Sends `count` words of a list of form `nth`, from word `first` on, to word `at` of a buffer. It goes with the next `flush` of `staging`,
/// and when that is full it flushes by itself.
pub fn World.send_dense(mut w: World, g: gpu.Gpu, mut c: gpu.Commands, nth: u64, list: u64, first: u64, count: u64, to: gpu.Buffer, at: u64) needs { gpu.Driver }
```

## `flat.blood`: 2D drawing: images and parts of images, boxes with round corners, circles and text, in exactly the order they were added

```blood
/// Collects one frame of quads and draws them in the order they were added.
///
/// ```
/// flat.begin(1280.0, 720.0)
/// flat.text("Score 10", math.Vec2.new(16.0, 12.0), 24.0, sack.Color.WHITE)
/// flat.upload(mut gpu, mut commands)   // before the render pass
/// flat.draw(mut commands, mut pass)    // inside it
/// ```
pub struct Flat {
    pub font: Font
    /// Images with a paint: their numbers, where those are on the card, and a pipeline for each way to blend and one for the light of
    /// lamps. All are made when the first one comes.
    painted: Vec<f32> = []
    /// Shows whole pixels, for pixel art.
    pub blocky: bool = false
    glazed: Vec<f32> = []
    glaze_buffer: Option<gpu.Buffer> = .None
    glaze_ids: Vec<u64> = []
    glaze_pipes: Vec<GlazePipes> = []
    // private state
}

/// How an image is drawn.
@derive(Copy)
pub struct ImageStyle {
    pub color: sack.Color = sack.Color.WHITE
    /// Clockwise on screen, in radians.
    pub turn: f32 = 0.0
    /// The part that shows, from the left, the top, the right and the bottom, each from 0 to 1.
    pub part: [f32; 4] = [0.0, 0.0, 1.0, 1.0]
    pub blend: sack.Blend = sack.Blend.Cover
    /// Blends between pixels. Pixel art turns it off.
    pub smooth: bool = true
}

/// The same complete flat-painter specification for inventories and ordinary drawing.
pub fn flat_spec(output: gpu.Format, samples: u32, blend: gpu.Blend, lit: bool = false) -> gpu.GraphicsSpec

/// Builds the pipeline and bakes the font. `output` and `samples` describe the target it draws in. In an `.R8` it draws
/// how much of each pixel is covered, whatever the colours are.
pub fn Flat.open(mut g: gpu.Gpu, output: gpu.Format, samples: u32 = 1) -> Flat needs { gpu.Driver } fails { gpu.Error }

/// Another one for another target, with the letters of this one. Baking a font takes longer than a frame, so what opens in the middle of a
/// game takes this way.
pub fn Flat.beside(f: Flat, mut g: gpu.Gpu, output: gpu.Format, samples: u32 = 1) -> Flat needs { gpu.Driver } fails { gpu.Error }

/// Releases the staging memory. The GPU owns the rest.
pub fn Flat.close(move f: Flat, g: gpu.Gpu) needs { gpu.Driver }

/// Starts a frame for a target of `width` by `height` pixels.
pub fn Flat.begin(mut f: Flat, width: f32, height: f32)

/// What is drawn from now on lies in this part, in pixels from its own top left corner, and is cut off at its edges.
pub fn Flat.open_part(mut f: Flat, area: [u32; 4])

/// Draws that the quads take.
pub fn Flat.batches(f: Flat) -> u64

/// Quads added since `begin`.
pub fn Flat.count(f: Flat) -> u64

/// Draws an image. `at` is its centre in pixels, and `half` is half its size. A negative `half` mirrors it.
pub fn Flat.image(mut f: Flat, image: gpu.Texture, at: math.Vec2, half: math.Vec2, how: ImageStyle = ImageStyle {})

/// Draws a filled box whose corners are rounded by `radius` pixels. A square with a radius of half
/// its side is a circle.
pub fn Flat.block(mut f: Flat, at: math.Vec2, half: math.Vec2, turn: f32, radius: f32, color: sack.Color, blend: sack.Blend = sack.Blend.Cover)

/// Draws one line of text from its top left corner, `size` pixels high. `turn` is clockwise around that
/// corner, in radians.
pub fn Flat.text(mut f: Flat, text: str, at: math.Vec2, size: f32, color: sack.Color, turn: f32 = 0.0)

/// Sends the quads to the GPU. The buffer grows when a frame needs more than any before.
pub fn Flat.upload(mut f: Flat, mut g: gpu.Gpu, mut c: gpu.Commands) needs { gpu.Driver } fails { gpu.Error }

/// Draws the quads into the open pass. `light` is what lamps leave on each place of the picture, for the quads that they light.
pub fn Flat.draw(f: Flat, mut c: gpu.Commands, mut p: gpu.RenderPass, light: Option<LitBy> = .None) needs { gpu.Driver }

/// A colour channel as light, from the sRGB value a person picks.
pub fn linear(channel: f32) -> f32

/// Turns the 2D half of a scene into quads: draws in their order, then the HUD over them. `images` has a
/// texture for each of the scene's. What lies outside the view is left out. With `scene.views` each part has the draws as its camera sees
/// them, and the HUD lies over all of them. With `dusky`, `draw` gets the light of lamps.
pub fn Flat.lay_out(mut f: Flat, scene: sack.Scene, images: Vec<gpu.Texture>, view: math.Vec2, dusky: bool = false)
```

## `flat_light.blood`: The light on flat things, between the scene that says it and the layer that works it out

```blood
/// The texture that a layer makes when `Plan.dusk` has any part: `.Rgba16Float`, as large as the picture or an even part of it.
pub const FLAT_LIGHT: str = "flat light"

/// What a scene says about the light on its flat things.
pub struct Dusk {
    /// The light where no lamp shines, linear.
    pub ambient: [f32; 3] = [1.0, 1.0, 1.0]
    pub lamps: Vec<sack.Lamp2> = []
    /// What throws shadows, and the image of what shows one. What `Flat.shadow` draws from it covers at least half where light stops.
    /// What is farther from each part than that part is long is not in it.
    pub casters: Vec<(sack.Draw2, Option<gpu.Texture>)> = []
    /// One, or one for each who has a part of the picture.
    pub parts: Vec<DuskPart> = []
    /// Each pixel of an image has one light, as pixel art asks for.
    pub blocky: bool = false
    /// How many units of the world a pixel of the art is, with `blocky`: see `art_pixel`. Shapes and the background have one light in
    /// each square of that size. With 0 nobody knows it, and light is smooth on them.
    pub pixel: f32 = 0.0
    /// The scene's time in seconds, by which flags wave.
    pub now: f64 = 0.0
    /// The scene asks for a diffuse bounce, and the images needed to draw its reflectors.
    pub bounce2: bool = false
    /// The finite share that casting surfaces reflect, from 0 to 1.
    pub reflects2: f32 = 0.6
    pub pictures: Vec<gpu.Texture> = []
}

/// A part of the picture with a camera of its own.
@derive(Copy)
pub struct DuskPart {
    /// Its pixels: left, top, width and height.
    pub area: [u32; 4]
    /// With the size of this part as its view.
    pub camera: sack.Camera2
    /// Pixels in one metre.
    pub metre: f32
}

/// How many units of the world a pixel of the art is: the scale that most images of a scene have. 0 when no image says so.
///
/// An image that is stretched does not count, and all others count alike wherever they are, so the answer stays the same while the camera
/// moves and while something grows for a moment.
pub fn art_pixel(scene: sack.Scene) -> f32

/// What a scene says, for these parts of a picture and their cameras. The things that throw shadows are not in it.
pub fn Dusk.of(scene: sack.Scene, lookers: [([u32; 4], sack.Camera2)]) -> Dusk

/// How far the picture of a draw reaches from its middle, in units of the world, however it is turned.
pub fn reach_of(d: sack.Draw2, image: Option<gpu.Texture>) -> f32

/// What `Flat.draw` needs to light its quads.
pub struct LitBy {
    pub map: gpu.Sampled
    /// For each part of the picture what `DuskPart.numbers` says.
    pub parts: Vec<Vec<f32>>
}

/// Draws one thing that throws a shadow, as solid as it is in the picture. The middle of its picture is at `at`, in pixels, and a unit of
/// the world is `zoom` pixels. `smooth` is that of the picture, or a shadow would have another edge than the thing.
pub fn Flat.shadow(mut f: Flat, d: sack.Draw2, image: Option<gpu.Texture>, at: math.Vec2, zoom: f32, smooth: bool, now: f64 = 0.0)

/// A casting surface in its own colour, for diffuse light transport. An outline and the ink of a flash are no new surface.
pub fn Flat.reflector(mut f: Flat, d: sack.Draw2, image: Option<gpu.Texture>, at: math.Vec2, zoom: f32, smooth: bool, now: f64, pictures: [gpu.Texture])
```

## `font.blood`: A font drawn with strokes, made for this engine, covering printable ASCII

```blood
/// The baked font: one byte per texel, 255 on a stroke and 0 at `REACH` units from it.
pub struct Font {
    pub width: u32
    pub height: u32
    pub texels: Vec<u8>
    // private state
}

/// One letter of a line, placed: its box from the top left corner of the text, and its place in the
/// atlas as left, top, right and bottom from 0 to 1.
@derive(Copy)
pub struct Glyph {
    pub center: math.Vec2
    pub half: math.Vec2
    pub uv: [f32; 4]
}

/// Measures every letter. It takes some tens of milliseconds, once.
pub fn Font.bake() -> Font

/// How wide a line is at `size` pixels per em.
pub fn Font.measure(f: Font, text: str, size: f32) -> f32

/// Places every visible letter of a line. The line's box is `size` high, and `+Y` is down.
pub fn Font.layout(f: Font, text: str, size: f32, mut out: Vec<Glyph>)

/// The distance in units from `at` to the strokes of a letter. Textures made in code use it.
pub fn stroke_distance(letter: u8, at: math.Vec2) -> f32
```

## `frame.blood`: The frame while it is drawn: what a pass may use, and short ways to do what most passes do

```blood
/// The passes of the renderer. Each layer adds its own to the plan, draws the ones it knows, and hands
/// the others to the layer below it. `package.blood` shows a complete one.
pub service Passes {
    /// Adds the pipelines of this layer, then hands the inventory down.
    fn prepare(mut p: Preparation);
    /// Draws a loading picture without advancing frame history or consuming a loan.
    fn draw_loading(mut g: gpu.Gpu, mut c: gpu.Commands, mut f: Frame, target: gpu.Texture, clear: [f32; 4]) -> bool fails { gpu.Error };
    /// Adds this layer's passes to the plan, and lets the layers below add theirs.
    fn list(mut plan: Plan);
    /// Records the pass that `f.name` names.
    fn run(mut g: gpu.Gpu, mut c: gpu.Commands, mut f: Frame) fails { gpu.Error };
}

/// The bottom layer. A pass that arrives here was handed down by every layer.
pub layer NoMore: Passes

/// The engine's own passes. `platform.Native` holds it. Name your layers after it.
pub bundle Engine = { ScopedState, NoMore, Pictures, Standard }

/// Everything a pass can use. `Passes.run` gets it with the name of the pass to draw.
///
/// It shows one view at a time. While another one is drawn, the renderer keeps what this one has.
pub struct Frame {
    /// The pass that is drawn now.
    pub name: str = ""
    pub view: View = View {}
    /// Models, instances, materials and lights in GPU buffers.
    pub world: World
    /// Reads between texels and holds the edge.
    pub smooth: gpu.Sampler
    /// Reads whole texels and holds the edge.
    pub sharp: gpu.Sampler
    /// Reads between texels and repeats.
    pub tiled: gpu.Sampler
    /// Compares a depth with a shadow map.
    pub compare: gpu.Sampler
    pub flat: Flat
    pub cards: Cards

    /// The light on flat things, when the picture is not as bright as day: see `FLAT_LIGHT`.
    pub dusk: Dusk = Dusk {}
    /// What a 2D picture shows where nothing is.
    pub background: sack.Color = sack.Color.BLACK

    /// What this picture still lacks and what helps, in words, from a pass that needs many frames: "path tracing has 212 paths of a
    /// pixel so far. Run more `--frames`". Empty when it is as good as it gets. It starts empty in each frame. See
    /// `Renderer.unfinished`.
    pub unfinished: str = ""

    // private state
}

/// The image at a path of the asset folder, for a pass that shows images of its own. `.None` while nobody has
/// it. The host then loads it, and a later frame gets it. While it is on its way, the answer is a picture that
/// covers nothing.
pub fn Frame.image(mut f: Frame, path: str) -> Option<gpu.Texture>

/// Requests an image like `image`, but returns None until its pixels arrive. A pass that reads
/// numeric maps can then use its flat default instead of treating the transparent placeholder as data.
pub fn Frame.loaded_image(mut f: Frame, path: str) -> Option<gpu.Texture>

/// Reports a mistake of the pass that runs now. The first one of a frame is what `draw` fails with.
pub fn Frame.refuse(mut f: Frame, why: str)

/// A texture by its name. `NAME.last` is what it held one frame ago, which is of use when
/// `f.view.steady`.
pub fn Frame.texture(mut f: Frame, name: str) -> gpu.Texture

/// Whether a pass of this frame lists a texture or a buffer under `writes`. A layer that rests while nothing changes asks it about what others may
/// change on the graphics card, such as `ADDED_LAMPS`.
pub fn Frame.writes(f: Frame, name: str) -> bool

/// A buffer by its name.
pub fn Frame.buffer(mut f: Frame, name: str) -> gpu.Buffer

/// A texture to read between texels, or whole texels when it holds depth.
pub fn Frame.sampled(mut f: Frame, name: str) -> gpu.Sampled

/// A texture to read whole texels of, for numbers that must not blend, such as normals.
pub fn Frame.whole(mut f: Frame, name: str) -> gpu.Sampled

/// How `Frame.render` starts.
@derive(Copy)
pub struct Start {
    /// What fills a texture that this pass makes.
    pub clear: [f32; 4] = [0.0, 0.0, 0.0, 0.0]
    pub clear_depth: f32 = 0.0
    pub layer: u32 = 0
}

/// Starts drawing into textures by name. The ones this pass makes are cleared, and the others keep what
/// they show. `depth` may be empty.
pub fn Frame.render(mut f: Frame, mut c: gpu.Commands, names: [str], depth: str, how: Start = Start {}) -> gpu.RenderPass needs { gpu.Driver }

/// A pipeline that is built the first time and kept under `name`.
pub fn Frame.pipeline(mut f: Frame, mut g: gpu.Gpu, name: str, build: () -> gpu.GraphicsSpec) -> gpu.Pipeline needs { gpu.Driver } fails { gpu.Error }

/// A compute pipeline that is built the first time and kept under `name`.
pub fn Frame.compute_pipeline(mut f: Frame, mut g: gpu.Gpu, name: str, build: () -> gpu.Shader) -> gpu.ComputePipeline needs { gpu.Driver } fails { gpu.Error }

/// A pipeline that may arrive after play starts. A scheduled host takes new jobs through `Renderer.take_pipeline_requests`.
/// While it prepares, the answer is None and the rest of the picture goes on. Ask for every program in a family first,
/// then draw it only when all are Some. Exact pictures and callers without a scheduled host prepare at once.
pub fn Frame.pipeline_when_ready(mut f: Frame, mut g: gpu.Gpu, name: str, build: () -> gpu.GraphicsSpec) -> Option<gpu.Pipeline> needs { gpu.Driver } fails { gpu.Error }

/// The compute form of `pipeline_when_ready`.
pub fn Frame.compute_pipeline_when_ready(mut f: Frame, mut g: gpu.Gpu, name: str, build: () -> gpu.Shader) -> Option<gpu.ComputePipeline> needs { gpu.Driver } fails { gpu.Error }

/// Requests a complete retained family without making backend inputs in the draw. Checks every member, with at most two pending requests.
/// Scheduled hosts take missing jobs through `Renderer.take_pipeline_requests`; exact and unmanaged pictures prepare at once.
pub fn Frame.pipelines_when_ready(mut f: Frame, mut g: gpu.Gpu, family: str, jobs: [gpu.PipelineJob]) -> bool needs { gpu.Driver } fails { gpu.Error }

/// How `Frame.cover` draws.
pub struct CoverSpec {
    pub blend: gpu.Blend = gpu.Blend.Opaque
    /// The pass's own numbers, four at a time: uniform 1 of its shader.
    pub numbers: Vec<f32> = []
    /// Draws only where nothing solid is. The pass lists `depth` under `writes`.
    pub behind: bool = false
}

/// Draws the whole picture with a fragment shader, which is all that most passes do. What the pass reads
/// is bound in the order it is listed, from slot 0, textures before buffers. It draws into everything
/// the pass writes and makes, but `depth`.
///
/// ```
/// f.cover(mut g, mut c, blend: .Multiply, numbers: [0.4, 0.0, 0.0, 0.0]) { vignette_fs() }?
/// ```
pub fn Frame.cover(mut f: Frame, mut g: gpu.Gpu, mut c: gpu.Commands, how: CoverSpec, shader: () -> gpu.Shader) needs { gpu.Driver } fails { gpu.Error }

/// How `Frame.compute` runs.
pub struct ComputeSpec {
    /// The pass's own numbers, four at a time: uniform 1 of its shader.
    pub numbers: Vec<f32> = []
    /// Workgroups to run. Without them there are as many as cover the first texture that is written.
    pub groups: [u32; 3] = [0, 0, 0]
}

/// Runs one compute shader over what the pass writes. Reads are bound as in `cover`. What the pass makes
/// and then what it writes are bound in the order they are listed, textures before buffers.
pub fn Frame.compute(mut f: Frame, mut g: gpu.Gpu, mut c: gpu.Commands, how: ComputeSpec, shader: () -> gpu.Shader) needs { gpu.Driver } fails { gpu.Error }

/// The numbers of the sun's shadow maps, for a shader that includes `shadow.slangh`.
pub fn Frame.shadow_numbers(f: Frame) -> Vec<f32>

/// The shared maps beyond 80 metres, for a shader that includes `shadow.slangh`. With no far maps it binds the near array;
/// `shadow_numbers` then marks every far layer absent, so the shader never reads that array as a far map.
pub fn Frame.far_shadow(f: Frame) -> gpu.Sampled

/// The air before see-through things, to bind where a shader calls `veil_before`. It is there in every frame.
pub fn Frame.veil(f: Frame) -> gpu.Sampled
```

## `glaze.blood`: The optional sprite path

```blood
/// Prepares all blend states of a sprite program at load. Values and textures never enter these keys.
pub fn Flat.ready_glaze(mut f: Flat, mut g: gpu.Gpu, id: u64, vertex: gpu.Shader, fragment: gpu.Shader) needs { gpu.Driver } fails { gpu.Error }

/// The complete generated-sprite specification, shared by drawing and catalog preparation.
pub fn glaze_spec(vertex: gpu.Shader, fragment: gpu.Shader, output: gpu.Format, samples: u32, blend: gpu.Blend) -> gpu.GraphicsSpec

/// Whether this picture has uploaded a sprite using this generated program.
pub fn Flat.uses_glaze(f: Flat, id: u64) -> bool

/// The first sprite program that was drawn without its generated preparation layer.
pub fn Flat.missing_glaze(f: Flat) -> Option<u64>

/// Keeps a refused optional program as ordinary sprites, including records already uploaded for this picture.
/// The diagnostic is reported once. Pending compilation and a lost device must still be retried by the host.
pub fn Flat.plain_glaze(mut f: Flat, mut g: gpu.Gpu, mut c: gpu.Commands, id: u64, why: str) needs { gpu.Driver } fails { gpu.Error }
```

## `glaze_reload.blood`: A whole developer shader delivery

```blood
/// Versioned bytes written by `sack run --watch`. The id describes the component schema; revision describes its code.
@derive(std.Json)
pub struct GlazeCode {
    pub version: u32 = 1
    pub id: u64
    pub revision: str
    pub vertex_dxil: Vec<u8>
    pub vertex_spirv: Vec<u8>
    pub vertex_wgsl: str
    pub vertex_msl: str
    pub fragment_dxil: Vec<u8>
    pub fragment_spirv: Vec<u8>
    pub fragment_wgsl: str
    pub fragment_msl: str
}

/// Keeps the generated delivery's identity beside prepared pipelines. It performs no file access.
pub fn Flat.glaze_source(mut f: Flat, id: u64, source: str, revision: str)

/// Developer deliveries used by this renderer. An ordinary game has none.
pub fn Renderer.glaze_sources(r: Renderer) -> Vec<str>

/// Replaces all blend variants together before a frame starts. Failure leaves the previous program ready.
pub fn Renderer.reload_glaze(mut r: Renderer, mut g: gpu.Gpu, path: str, code: GlazeCode) -> bool needs { gpu.Driver } fails { gpu.Error }
```

## `kept.blood`: State that a host keeps across separate provide scopes

```blood
/// A host's kept handles by layer name. The default keeps every layer scoped as on the desktop.
pub service LayerState default ScopedState { fn handle(name: str) -> u64; }

/// Ordinary lexical layer state, without a host-owned handle.
pub layer ScopedState: LayerState { fn handle(_name: str) -> u64 { 0 } }

/// Supplies typed kept handles across separate exported calls. The generated host owns and drops them.
pub layer Retained(handles: Vec<(str, u64)>): LayerState needs { LayerState }

/// A layer initializer's handle, through an ordinary function call supported by Blood's layer steps.
pub fn layer_handle(name: str) -> u64 needs { LayerState }

/// Keeps typed layer state. Drop it after the GPU and all scopes that hold it have closed.
pub fn keep<T: std.Portable + std.Storable>(move state: T) -> u64 fails { gpu.Error }

/// Borrows kept state for a layer scope. Zero makes fresh lexical state. Check kept before using a nonzero handle.
pub fn hold<T: std.Portable + std.Storable>(id: u64, fresh: () -> T from { fresh }) -> std.sync.Shared<std.sync.Mutex<T>>

/// Whether a host handle still names this type of state. Zero always means ordinary lexical state.
pub fn kept<T: std.Portable + std.Storable>(id: u64) -> bool

/// Releases the host's ownership of kept state. Stale and wrong-type handles leave other state alone.
pub fn drop<T: std.Portable + std.Storable>(id: u64)
```

## `lamp_bodies.blood`: A point lamp's small closed body does not stop that lamp

```blood
/// Which current renderer instance is omitted only from this point lamp's shadows.
/// Extra zero-strength light records behind `light_count` hold its instance numbers.
pub fn World.lamp_body(w: World, lamp: u64, instance: u32) -> bool
```

## `lamps.blood`: Which lamps reach which place of the view, for any pass that lights something: surfaces, fog, particles

```blood
/// Three buffers to bind for `EACH_LAMP`, in this order.
@derive(Copy)
pub struct LampLists {
    /// 64 bytes a lamp, sorted by their nearest point. Then the lamps that GPU passes added.
    pub lamps: gpu.Buffer
    /// One bit for each lamp and tile of 16 by 16 pixels.
    pub bits: gpu.Buffer
    /// For each step of distance the first and the last lamp, then the sizes of the lists.
    pub steps: gpu.Buffer
}

/// The shadow maps of lamps, for passes that light the air: fog, smoke. `shaders/lamp_maps.slangh` reads them. A layer that
/// draws such maps names them in `World.lamp_maps` in every frame, before `.Ambient`.
@derive(Copy)
pub struct LampMaps {
    /// Two rows for each lamp with a map.
    pub cubes: gpu.Buffer
    pub atlas: gpu.Texture
}

/// A light field lent for this frame. It owns no texture; the lighting layer keeps and releases them.
/// Shaders include `engine/light/shaders/field.slangh`; `numbers` has that Field's layout.
pub struct BouncedLight {
    pub light: gpu.Sampled
    pub reach: gpu.Sampled
    pub numbers: Vec<f32>
}

/// How a layer lights see-through models in the place of the renderer. It names this in `World.glass_light` in every
/// frame, before `through` runs. Its shader sets `MAPS` and includes `shaders/model.slangh`, which holds the first eight
/// textures and the materials. The last texture is the air before the glass, `World.veil`: see `veil.slangh`.
pub struct GlassLight {
    /// From `Frame.glass_pipelines`.
    pub pipelines: Vec<gpu.Pipeline>
    /// Textures 8 and up, without the air, which `through` adds.
    pub maps: Vec<gpu.Sampled>
    /// Buffers, behind the materials.
    pub buffers: Vec<gpu.Buffer>
    /// Numbers for uniform slot 3.
    pub numbers: Vec<f32>
}

/// The buffer into which a compute pass appends lamps with `add_lamp`. The pass runs at `.Prepare` or
/// `.Surface` and lists this name under `writes`. It is there when `plan.has(render.ADDED_LAMPS)`.
pub const ADDED_LAMPS: str = "added lamps"

/// Lamps that GPU passes may add in one frame. More are left out.
pub const MOST_ADDED: u32 = 512
```

## `levels.blood`: Simpler versions of a model

```blood
/// A simpler version of a part.
pub struct Level {
    /// Three vertices of the part for each triangle.
    pub indices: Vec<u32>
    /// How far it is from the whole part, in metres of the model, counted as an eye does. `engine/detail` works it out.
    pub error: f32
}

/// The most steps of a model.
pub const MOST_STEPS: u64 = 6

/// All levels of a model, ready for the GPU. `Model.pack` holds them already, and `Renderer.bring_levels` takes them for a
/// model that is there.
pub struct Levels {
    // private state
}

/// Whether there are none.
pub fn Levels.is_empty(l: Levels) -> bool

/// Bytes that they take on the graphics card.
pub fn Levels.bytes(l: Levels) -> u64

/// The levels of a model alone, for one that is on the graphics card without them. It must be the same model.
pub fn Model.pack_levels(m: Model) -> Levels

/// How many simpler steps a model has. 0 is one that is always drawn whole.
pub fn World.steps_of(w: World, model: u64) -> u64

/// How far a step is from the whole model, in metres of the model. Step 0 is the whole one.
pub fn World.error_of(w: World, model: u64, step: u64) -> f32

/// The first index of piece `nth` of a model at a step, and how many.
pub fn World.range_of(w: World, model: u64, nth: u64, step: u64) -> (u32, u32)

/// Queues simpler versions for a model that is there or on its way. They change nothing when the model has become another one
/// meanwhile, or has levels already.
pub fn Renderer.bring_levels(mut r: Renderer, path: str, move levels: Levels)
```

## `loan.blood`: What a game lends to a pass for one picture

```blood
/// Holds something that a game lent until the picture is drawn. The layer that draws it keeps one. The package's
/// comment shows the whole way from a game to a pass.
///
/// The passes of a picture see what was lent for that picture and nothing older: `open` throws away what is left
/// of the last one.
pub linear struct Loan<T> {
    // private state
}

pub fn Loan.new<T: std.Portable>() -> Loan<T>

/// Takes in what the next picture shows. When a game lends twice, the last one counts.
pub fn Loan.lend<T: std.Portable + std.Storable>(l: Loan<T>, move thing: T)

/// Begins a picture: call it in `list`, once. False when nothing was lent since the last picture. Then nothing is
/// there either.
pub fn Loan.open<T: std.Portable>(l: Loan<T>) -> bool

/// Reads what was lent for this picture: `lent.with { menu => menu.is_open() }`. `.None` when nothing is there.
pub fn Loan.with<T: std.Portable + std.Storable, R>(l: Loan<T>, read: (T) -> R) -> Option<R>

/// Takes it out, for the only pass or the last one that needs it.
pub fn Loan.take<T: std.Portable + std.Storable>(l: Loan<T>) -> Option<T>

/// Gives back what `take` gave out, for a pass that is drawn more than once for one picture, as a measuring tool
/// does. The next `open` throws it away as before.
pub fn Loan.put_back<T: std.Portable + std.Storable>(l: Loan<T>, move thing: T)

/// Ends it. A layer's `defer` calls no generic function, so it goes through one of your own, as the package's
/// example does.
pub fn Loan.close<T: std.Portable>(move l: Loan<T>)

/// The words for `Plan.refuse` when a layer is there and nothing was lent. `layer` is what `main` provides, and
/// `call` is how a game lends.
pub fn not_lent(layer: str, call: str) -> str
```

## `model.blood`: Models as plain data

```blood
/// A model: parts that each have one material. Space is right-handed with `+Y` up, in metres. The front
/// of a triangle runs anticlockwise.
pub struct Model {
    pub parts: Vec<Part> = []
    /// Parts index it. Without any, every part looks like `Material {}`.
    pub materials: Vec<Material> = []
    /// Materials index it.
    pub pictures: Vec<Picture> = []
    /// How a model with joints stands when nobody bends it: three rows for each joint. Without them it stands in the space
    /// that its vertices are in.
    pub rest: Vec<math.Vec4> = []
    /// For which joints it is made: any number that differs between skeletons. A pose that says the same number in
    /// `sack.Joints.of` fits, and one with another number is for another version of the file. 0 for a model that does not say.
    pub skeleton: u64 = 0
    /// The rest weight of each shape. A scene can replace them with `Scene.reshape`.
    pub shape_weights: Vec<f32> = []
    /// What a layer draws in the place of the first parts, for a model of very many triangles.
    pub dense: Option<Dense> = .None
}

/// Triangles with one material. Every array but `indices` has one entry for each vertex, or is empty.
pub struct Part {
    pub positions: Vec<math.Vec3>
    /// Empty makes smooth ones.
    pub normals: Vec<math.Vec3> = []
    /// Along `+U` of the texture. `cross(normal, tangent) * w` points up the picture, against `+V`, as in
    /// glTF. So `w` is 1 unless the picture is mirrored. Normal maps need them.
    pub tangents: Vec<math.Vec4> = []
    /// `(0, 0)` is the top left corner of a picture.
    pub uvs: Vec<math.Vec2> = []
    /// Four joints that move each vertex, and how much each one counts. At most 256 joints.
    pub joints: Vec<[u16; 4]> = []
    pub weights: Vec<math.Vec4> = []
    /// Three for each triangle.
    pub indices: Vec<u32>
    pub material: u32 = 0
    /// Simpler versions, the finest first, for where the model looks small. `engine/detail` makes them.
    pub levels: Vec<Level> = []
    /// Sparse changes, added before the joints bend this part.
    pub shapes: Vec<Shape> = []
}

/// Pixels of four bytes, the top row first.
pub struct Picture {
    pub width: u32
    pub height: u32
    pub rgba: Vec<u8>
}

/// How a surface covers what is behind it.
@derive(Copy, Eq, Show)
pub enum Cover {
    Solid
    /// There where alpha is at least this, and not there elsewhere. For leaves and fences.
    Cut { from_: f32 }
    /// As much there as the alpha of its colour says: ghosts that fade away, smoke, stains. A window is `Glass`.
    Fade
    /// Lets light through, which takes on the colour. The eye sees it so, and under `light.Dynamic` it also falls so on what stands
    /// behind. What the glass mirrors keeps its full strength. `clear` is the share that passes: 1.0 is a window, and 0.3 is milk
    /// glass. White glass has no colour.
    ///
    /// It counts on the side that its front faces, like everything with one side. A closed pane counts once from anywhere outside.
    /// For a single sheet, or for a shade that one also sees from within, set `two_sided`. To let a pane fade away, lower
    /// the alpha of the colour that the scene gives it.
    Glass { clear: f32 }
}

/// How a surface reflects light: metallic and roughness, as in glTF. Colours are linear. A map
/// multiplies its number, and names a place in `Model.pictures`.
@derive(Copy)
pub struct Material {
    /// Its alpha counts with `Cut` and `Fade` alone. To see through a window, choose `cover: .Glass { clear: 0.9 }`.
    pub color: sack.Color = sack.Color.WHITE
    pub color_map: Option<u32> = .None
    /// 0 for everything but bare metal, which is 1.
    pub metallic: f32 = 0.0
    /// 0 is a mirror and 1 is chalk.
    pub roughness: f32 = 0.6
    /// Roughness in green and metallic in blue.
    pub kind_map: Option<u32> = .None
    pub normal_map: Option<u32> = .None
    pub normal_scale: f32 = 1.0
    /// Corners that light from all around does not reach, in red.
    pub occlusion_map: Option<u32> = .None
    pub occlusion: f32 = 1.0
    /// Light it gives off by itself. 1 is as bright as white paper in the same picture, by day and by night.
    pub glow: sack.Color = sack.Color.BLACK
    pub glow_map: Option<u32> = .None
    pub cover: Cover = Cover.Solid
    /// Shows both sides of its triangles.
    pub two_sided: bool = false
    /// Shows its colour and ignores light.
    pub flat: bool = false
    /// Places in a picture become `uv * scale + offset`.
    pub scale: math.Vec2 = math.Vec2.ONE
    pub offset: math.Vec2 = math.Vec2.ZERO
}

/// Says what is wrong with a model before a GPU reads past its end.
pub fn Model.check(m: Model, name: str) fails { gpu.Error }

/// A direction as two numbers from -1 to 1, as `fold` in `pass.slangh` makes them.
pub fn fold(n: math.Vec3) -> math.Vec2

/// Words in one vertex: position 3, texture place 2, folded normal 1, tangent 2.
pub const VERTEX_WORDS: u64 = 8

/// A box of these sides around the origin.
pub fn Model.box(sides: math.Vec3 = math.Vec3.ONE, material: Material = Material {}) -> Model

/// A flat square that faces up.
pub fn Model.ground(side: f32 = 200.0, material: Material = Material { color: sack.Color { r: 0.42, g: 0.42, b: 0.4, a: 1.0 }, roughness: 0.92 }) -> Model

/// A ball around the origin, with `rows` bands from pole to pole and twice as many around. It has
/// `4 * rows * (rows - 1)` triangles. The middle of a picture lies on the side of `+Z`.
pub fn Model.ball_of(radius: f32 = 0.5, rows: u32 = 24, material: Material = Material {}) -> Model requires rows >= 2
```

## `passes.blood`: The engine's own passes

```blood
pub layer Standard: Passes needs { Passes, gpu.Driver }

/// Where a draw's numbers come from: a vertex, its joints if it bends, and which instance it is.
pub fn model_slots(bends: bool, shapes: bool = false) -> Vec<gpu.VertexSlot>

/// Adds the renderer's models to the sun's maps, for a surface layer that returns them after a GPU refusal.
/// Its pass writes `shadow` and clears any maps that it needs to replace before calling this.
pub fn Frame.draw_shadows(mut f: Frame, mut g: gpu.Gpu, mut c: gpu.Commands) needs { gpu.Driver } fails { gpu.Error }

/// The pipelines for see-through models under the light of this shader, for `GlassLight`.
pub fn Frame.glass_pipelines(mut f: Frame, mut g: gpu.Gpu, name: str, light: () -> gpu.Shader) -> Vec<gpu.Pipeline> needs { gpu.Driver } fails { gpu.Error }

/// A part of the sorted see-through draws. The far edge is excluded and the near edge included, so
/// adjacent ranges draw each model once. Puffs precede all ranges, and cards follow all ranges.
@derive(Copy)
pub struct ThroughRange {
    pub far: f32 = std.f32.INFINITY
    pub near: f32 = no_near_edge()
    pub puffs: bool = true
    pub cards: bool = true
}

/// Whether a model centre belongs to this range. The full range includes every finite distance.
pub fn ThroughRange.contains(r: ThroughRange, distance: f32) -> bool

/// Draws a range of the engine's sorted glass, faded models, puffs and cards. A rendering layer may
/// interleave surfaces of its own by drawing disjoint ranges from far to near. The default is the
/// engine's complete see-through pass. This does not start or change any other pass.
pub fn Frame.through(mut f: Frame, mut g: gpu.Gpu, mut c: gpu.Commands, range: ThroughRange = ThroughRange {}) needs { gpu.Driver } fails { gpu.Error }

/// Prepares the light pipeline for surfaces drawn by another layer, before their first use during play.
pub fn Frame.ready_surfaces(mut f: Frame, mut g: gpu.Gpu) needs { gpu.Driver } fails { gpu.Error }

/// The flat passes shared by render.Engine and render.Flat2.
pub layer Pictures: Passes needs { Passes, gpu.Driver }

/// The engine's flat passes, with a named refusal for a scene that asks for 3D.
pub bundle Flat2 = { ScopedState, NoMore, Pictures, OnlyFlat }
```

## `plan.blood`: The plan of a frame: which passes run, in which order, and what each one reads and writes

```blood
/// The place of a pass in the frame. Passes run in this order. Those at the same place run in the
/// order they were added, except that a pass waits for the ones that make what it uses.
@derive(Copy, Eq, Show)
pub enum At {
    /// Tables, simulation and culling, before anything is drawn.
    Prepare
    /// Solid things that a pass of your own draws, such as virtual geometry. Make `depth`, `surface`,
    /// `albedo`, `glow` and `motion` here. The engine then lights them and
    /// draws its own models over the same depth.
    Surface
    /// Depth as the lights see it. Write `shadow` to add things that cast one.
    Shadow
    /// Solid things. The engine's pass here makes `hdr`, `ambient`, `surface`, `motion` and `depth`.
    Opaque
    /// What changes light from the surroundings: occlusion, bounced light, reflections. Write `ambient`.
    Ambient
    /// `ambient` joins `hdr`, and the sky fills what is empty.
    Combine
    /// Fog and clouds, over everything solid.
    Air
    /// All that stands behind see-through things is finished: what is solid, the sky, haze and fog. A pass that needs a copy of
    /// that takes it here, whatever order the layers are named in.
    Behind
    /// See-through things and particles.
    Through
    /// Work on the whole of `hdr`: antialiasing, bloom, lens effects.
    Lens
    /// `hdr` becomes `picture`.
    Tone
    /// 2D things and text, on `picture`.
    Overlay
}

/// How large a texture is, beside the picture.
@derive(Copy, Eq, Show)
pub enum Size {
    Full
    Half
    Quarter
    /// The three below follow the finished picture, also when `Plan.scale` draws the scene smaller.
    Picture
    HalfPicture
    QuarterPicture
    Fixed { width: u32, height: u32 }
}

/// Whether it follows the finished picture and not the size the scene is drawn at.
pub fn Size.of_picture(s: Size) -> bool

/// How a pass writes, which decides what its textures must allow.
@derive(Copy, Eq, Show)
pub enum By { Draw, Compute, Both }

/// Something a pass makes: a texture, or a buffer when `bytes` or `per_pixel` is above 0. The renderer creates it,
/// sizes it again with the window and frees it.
@derive(Eq)
pub struct Make {
    pub name: str
    /// Makes this only when no earlier pass does. Otherwise writes the matching texture. Among such
    /// declarations at the same place, the pass name decides who makes it. Ordinary duplicate makers remain errors.
    pub or_write: bool = false
    pub format: gpu.Format = .Rgba16Float
    pub size: Size = .Full
    pub shape: gpu.Shape = .Flat
    /// Slices of an array, or the depth of a volume.
    pub layers: u32 = 1
    pub mips: u32 = 1
    /// More than 1 for a target whose edges have several samples: 2, 4 or 8. No pass can read it. Resolve it into
    /// another texture.
    pub samples: u32 = 1
    /// Keeps last frame's too. A pass reads that as `NAME.last`.
    pub keep: bool = false
    pub bytes: u32 = 0
    /// Bytes for each pixel of `size`, for a buffer that holds a record for each. Do not work them out from `Plan.width`:
    /// a layer that lists its passes later may still have the scene drawn larger.
    pub per_pixel: u32 = 0
}

/// What a pass says about itself.
@derive(Eq)
pub struct Pass {
    pub name: str
    pub at: At = .Lens
    /// Names of what it reads. `NAME.last` is what a kept thing held one frame ago.
    pub reads: Vec<str> = []
    /// Names of what it changes and another pass has made.
    pub writes: Vec<str> = []
    /// What it creates.
    pub makes: Vec<Make> = []
    pub by: By = .Draw
    /// For work that rarely changes, such as a table. The pass runs again only when this number
    /// differs from the last time, and what it makes stays until then. 0 runs it every frame.
    pub key: u64 = 0
    /// For work that is the same for every view of a picture, such as the steps of particles or a table. It runs for the first view alone,
    /// and what it makes is there for all of them. So it may read nothing that each view has of its own. At `.Overlay` it runs in the
    /// end, and `picture` is then the whole one, with all views in it: so an interface lies over all of them.
    pub once: bool = false
}

/// How to add a pass: everything about it but the name.
pub struct PassSpec {
    pub at: At = .Lens
    pub reads: Vec<str> = []
    pub writes: Vec<str> = []
    pub makes: Vec<Make> = []
    pub by: By = .Draw
    pub key: u64 = 0
    pub once: bool = false
}

/// What can be drawn here. A layer that would like more takes what fits, and says so with `Plan.note`.
pub struct Limits {
    /// Colour-attachment bytes available to one render pass.
    pub color_bytes_per_sample: u32 = 128
    /// Whether RG11B10Float may be rendered into on this device.
    pub packed_float_targets: bool = true
    /// The largest `Plan.scale` for this picture, and why it is not larger.
    pub scale: f32 = 4.0
    pub why: str = ""
    /// How many samples a pixel the card has for edges, besides 1.
    pub samples: Vec<u32> = [2, 4, 8]
    /// Writable storage textures that a shader stage may bind on this card.
    pub storage_textures: u32 = 8
    /// Storage buffers that a shader stage may bind on this card.
    pub storage_buffers: u32 = 8
    /// Whether the host can wait for GPU work and synchronous pipeline preparation.
    pub waits: bool = true
    /// The opened device; retained layers use it to discard old preparation state.
    pub device: u64 = 0
}

/// The light of a frame that comes from far away, and how far its camera opens. It is what the scene says. A layer that knows
/// the sky better changes it in `list`, and everything that asks for the sun or the sky then gets that one.
@derive(Copy)
pub struct Outside {
    pub sun: Option<Sun> = .None
    /// Its `light` is worked out already, and never `sack.FROM_SUN`.
    pub sky: sack.Sky = sack.Sky { light: 0.7 }
    /// What light is multiplied by once the camera has adapted.
    pub exposure: f32 = 1.0
    /// For `Outside.adapt`: what lamps send to the place that the camera looks at, in lux, and the scene's `exposure` and
    /// `adapts`.
    pub lamps: f32 = 0.0
    pub gain: f32 = 1.0
    pub adapts: bool = true
    /// How fast the camera adapts. With 2.5 it is there within about a second. A layer whose light changes by itself within
    /// seconds, as in a time lapse, asks for more.
    pub pace: f32 = 2.5
    /// Where the camera stands, and where it looks.
    pub eye: sack.Eye3 = sack.Eye3 {}
    /// The scene's `now`: simulated seconds, which stand still in a pause. `Plan.time` goes on.
    pub now: f64 = 0.0
    /// What the player wishes of the picture.
    pub wishes: sack.Wishes = sack.Wishes {}
}

/// What a scene says about it.
pub fn Outside.of(scene: sack.Scene, eye: Option<sack.Eye3> = .None) -> Outside

/// Lets the camera adapt to this much light from the sun and the sky together, in lux, besides that of the lamps.
pub fn Outside.adapt(mut o: Outside, lux: f32)

/// The passes of one frame. A layer of `render.Passes` adds to it in `list`.
pub struct Plan {
    /// A host asks for the words of the menus only while a voice listens. A UI layer fills them in once, for the whole window.
    pub reading: Option<sack.OnScreen> = .None
    /// The language of the menus. This needs no description of their widgets.
    pub language: str = "en"
    /// A host asks the UI for just the text keys of visible captions. Off leaves both lists empty.
    pub caption_keys: Vec<str> = []
    pub caption_words: Vec<(str, str)> = []
    pub caption_ui: bool = false
    /// Whether the frame shows anything in 3D. Without it the engine only draws `picture`.
    pub space: bool = true
    /// The parts of a flat picture in which lamps or the dark change how things look, in pixels: left, top, width and height. One when
    /// one looks at all of it, and none in 3D or in full daylight. A layer that works out their light makes `FLAT_LIGHT` then. It may go on to
    /// list its passes for a while after that, so that their textures stay. `Frame.dusk` has no part then, and they draw nothing.
    pub dusk: Vec<[u32; 4]> = []
    /// A flat scene asks for one diffuse bounce from its casting surfaces.
    pub bounce2: bool = false
    /// The size of the picture in pixels.
    pub width: u32 = 1280
    pub height: u32 = 720
    /// Differs whenever the light of the sky or the ground does. Passes that make tables of it use it as `key`.
    pub sky_key: u64 = 1
    /// The sun, the sky and the exposure. See `Outside`.
    pub outside: Outside = Outside {}
    /// A layer shows the fog of the sky. When none does, the scene's fog is a line in `Renderer.problems`.
    pub shows_fog: bool = false
    /// Counts up by one each frame.
    pub frame: u32 = 1
    /// Seconds since the start, as `Renderer.time` has them.
    pub time: f32 = 0.0
    /// `View.number` of the view that this is the plan of. No other view of any renderer has the same. A layer that keeps something from
    /// frame to frame outside of the textures of its passes keeps it for each number, or two views would share one past.
    pub view: u64 = 0
    /// Texels along one side of this view's shadow maps.
    pub map_side: u32 = MAP_SIDE
    /// Where this view is seen from.
    pub eye: sack.Eye3 = sack.Eye3 {}
    /// The picture has several views, such as a split screen. Each has a plan of its own. A layer that cannot do that yet says so with
    /// `one_view`.
    pub several: bool = false
    /// It is not the plan of the first view, so the passes with `once` have run. These are the names of what they made.
    follows: bool = false
    shared: Vec<str> = []
    /// Nothing of the last frame may be kept: this is the first one, or the camera has jumped. A layer that knows of a jump of its
    /// own, such as a sky from noon to midnight, sets it in `list`.
    pub cut: bool = false
    /// A layer lights a grid of fog at `.Air` and takes smoke from others into it, up to so many metres from the camera: see `World.fog_grid`.
    /// 0 when nobody does. The layer sets it before it hands `list` on.
    pub smoke_reach: f32 = 0.0
    /// A stage knows a volume effect. Prepare its fog-lighting pipelines before the first burst.
    pub smoke_known: bool = false
    /// Draws the scene at this share of the picture's width and height, from 0.1 to 4. A pass that scales it to the
    /// picture sets it in `list`.
    pub scale: f32 = 1.0
    /// Shifts the scene by a part of a drawn pixel, from -0.5 to 0.5. An antialiasing pass sets it in `list`.
    pub jitter: math.Vec2 = math.Vec2.ZERO
    /// Added to the mip level of every texture of a model. Below 0 is sharper.
    pub mip_bias: f32 = 0.0
    /// A layer wants to know what stands around the camera, also over it and behind it: the texture `above` then has the depth of that, as
    /// seen from straight above, and `View.above` how it was drawn. Set it before you hand `list` on. Without it nobody draws that.
    pub from_above: bool = false
    /// A later pass gathers several frames into one. Leaves far away are then drawn by chance, as often as they cover
    /// a pixel.
    pub gathers: bool = false
    /// Another layer works out all light of this picture by itself. Passes that only light the scene stay away then:
    /// `engine/light`, and the mirror images of `engine/lens`. Such a layer sets it before it hands `list` on.
    pub lit: bool = false
    /// Another pass applies direct sunlight and lamps. The engine's solid passes leave that light out.
    pub direct_light: bool = false
    /// A lighting layer needs the small closed bodies around point lamps. Basic light keeps no closure geometry.
    pub lamp_bodies: bool = false
    /// Draws the edges of the engine's own models with this many samples: 1, 2, 4 or 8.
    pub samples: u32 = 1
    /// The scene shows a model with a finer form than the renderer draws: `Model.dense`. A layer gets ready for those only then.
    pub shows_dense: bool = false
    /// And somebody needs the finer form, because the simpler one is too rough or has too many triangles. Then the layer lists its passes
    /// and sets `draws_dense`, so that the renderer leaves the others out.
    pub wants_dense: bool = false
    pub draws_dense: bool = false
    /// The world shared by every view of this frame, for a layer whose state belongs to a renderer.
    pub world: u64 = 0
    pub limits: Limits = Limits {}
    /// The run has to give the same pictures every time, on every computer: `Renderer.exact`. A pass then looks at no clock, and
    /// does in each frame what it always does.
    pub exact: bool = false
    /// Nothing moves, and a pass uses that for work that takes many frames, or shows what came of it. So how long the last frame
    /// took says nothing about how heavy the picture is, and another size would throw that work away: `engine/lens` keeps the
    /// size as it is. Whoever does that work sets it, before it hands `list` on.
    pub unhurried: bool = false
    /// The sun casts shadows beyond 80 metres when anything stands there. `lens.Player.far_shadows` can turn them off.
    /// All views share the maps, so turning them off in one view turns them off for everybody.
    pub far_shadows: bool = true
    /// Bounds of static solids drawn by layers, also when the camera cannot see them.
    pub shadow_casters: Vec<ShadowCaster> = []
    pub passes: Vec<Pass> = []
    /// Replacements wait until all layers have listed, so either layer may be inside the other.
    replacements: Vec<(str, Pass)> = []
    /// A default listed later must respect an earlier layer's explicit removal.
    omitted: Vec<str> = []
    /// See `note`.
    notes: Vec<str> = []
    // private state
}

/// An empty plan, for a test of a layer. The renderer fills its own for each view.
pub fn Plan.new() -> Plan

/// Stops the frame with a reason, for a layer that lacks what it needs. `draw` fails with the first one.
pub fn Plan.refuse(mut p: Plan, why: str)

/// Whether this is the plan of the first view. Whoever has something for the whole picture does it with that one: opens a `Loan`, or lists
/// a pass with `once`.
pub fn Plan.is_first(p: Plan) -> bool

/// For a layer that keeps something about its picture and has only one place for it: `plan.one_view("light.Dynamic")`. A picture with one
/// view goes on, and one with several stops and names the layer. Drawn all the same, each view would show what is left of the others.
pub fn Plan.one_view(mut p: Plan, layer: str)

/// Says something once that a person should know, while the frame is drawn all the same: that a setting does not fit
/// here, and what is drawn instead. `Renderer.problems` has the line, and a game's window prints it.
pub fn Plan.note(mut p: Plan, line: str)

/// Adds a pass: `plan.pass("vignette", at: .Lens, writes: ["hdr"])`.
pub fn Plan.pass(mut p: Plan, name: str, move how: PassSpec = PassSpec {})

/// Takes a pass out, for a layer that does its work another way.
pub fn Plan.drop(mut p: Plan, name: str)

/// Replaces a pass after every layer has listed, wherever its layer stands. If `old` is absent, adds nothing.
/// Give the replacement its own name so its layer alone draws it. Two replacements for one pass are an error.
/// An absent source is noted once in `Renderer.problems`.
pub fn Plan.replace(mut p: Plan, old: str, name: str, move how: PassSpec)

/// Whether some pass makes this.
pub fn Plan.has(p: Plan, name: str) -> bool

/// The texture that holds the finished picture. It comes from outside, so no pass makes it.
pub const PICTURE: str = "picture"

/// One texture or buffer of the frame, and where in the order it is alive.
@derive(Eq)
pub struct Need {
    pub make: Make
    pub maker: u64
    /// The last pass that touches it, by its place in the order.
    pub last: u64
    pub sampled: bool = false
    pub target: bool = false
    pub written: bool = false
    /// It outlives the frame: kept for the next one, or made by a pass that does not run each time.
    pub stays: bool = false
}

/// A plan in the order it runs, with every name resolved.
pub struct Order {
    pub passes: Vec<Pass>
    pub needs: Vec<Need>
    /// Optional replacements whose source pass was absent. The renderer reports each line once.
    pub notes: Vec<str> = []
}

/// Puts the passes in order and checks that each one finds what it reads. The message names the pass
/// that asks and, where there is one, the pass that could help.
pub fn Plan.order(p: Plan) -> Order fails { gpu.Error }
pub fn At.rank(a: At) -> u64

/// The pixels of a texture beside a picture of `width` by `height`.
pub fn Size.pixels(s: Size, width: u32, height: u32) -> (u32, u32)

/// The order as text, one pass a line: what it reads, then what it writes and makes.
pub fn Order.text(o: Order) -> str

/// Which needs may share one texture: for each, the number of its slot. Two share when they look the
/// same and the first is finished before the second begins.
pub fn Order.slots(o: Order) -> Vec<u64>
```

## `preparation.blood`: The pipelines a game's provided layers can need, before play begins

```blood
/// Loading order: what the first picture needs, other features, and modes the player has switched off.
@derive(Copy, Eq)
pub enum LoadOrder { First, Later, Last }

/// A pipeline specification with its place in loading.
pub enum PipelineWant {
    Drawing { name: str, spec: gpu.GraphicsSpec, order: LoadOrder }
    Computing { name: str, shader: gpu.Shader, order: LoadOrder }
}

/// A layer adds its inventory in `Passes.prepare`. Specifications are shared with its ordinary drawing factories.
/// A flat game leaves `space` false, so no layer prepares 3D for it. No textures, loans or simulated frames are needed.
pub struct Preparation {
    /// Colour-attachment bytes allowed in one render pass on the opened device.
    pub color_bytes_per_sample: u32 = 128
    /// Writable storage textures available to one shader stage.
    pub storage_textures: u32 = 8
    /// Storage buffers available to one shader stage.
    pub storage_buffers: u32 = 8
    /// Whether this host can prepare pipelines synchronously.
    pub waits: bool = true
    /// Whether RG11B10Float may be a colour target.
    pub packed_float_targets: bool = true
    pub space: bool = false
    /// Loaded model metadata is available. Model-only states not found there can stay Last.
    pub models_known: bool = false
    /// A loaded model bends, including one not yet drawn by the scene.
    pub bends: bool = true
    /// A loaded model has sparse shapes. No shape programs are requested otherwise.
    pub shapes: bool = false
    /// A loaded model has a clustered form, including one not yet drawn by the scene.
    pub dense: bool = true
    /// A diagnostic texture view can replace the game picture.
    pub inspection: bool = true
    /// A provided layer asks for the shared scene used by ray queries.
    pub rays: bool = false
    /// A declared effects bank contains volume smoke, even before its first burst.
    pub smoke: bool = false
    /// A provided atmosphere supplies the fog grid used by shared lighting.
    pub air: bool = false
    /// The first picture gets deferred surfaces from a layer, so their shared lighting is First too.
    pub surfaces: bool = false
    /// Loaded models have glass, so their lighting programs belong to the chosen inventory too.
    pub panes: bool = false
    /// Loaded models have faded or glass pieces, which need a lighting layer's see-through family.
    pub transparent: bool = false
    /// The chosen picture has cards, bands or old-style puffs. Unknown inventories keep their usual families.
    pub cards: bool = true
    pub bands: bool = true
    pub puffs: bool = true
    /// Blend families of the selected flat scene. Plain covering remains ready for menus.
    pub flat_blends: Vec<sack.Blend> = [.Cover, .Multiply, .Screen]
    pub paint_blends: Vec<sack.Blend> = [.Cover, .Multiply, .Screen]
    /// A scene instance is mirrored. See-through drawing then needs its mirrored family too.
    pub mirrored: bool = false
    pub samples: Vec<u32> = []
    pub output: gpu.Format = .Rgba8Srgb
    /// Settings of the first picture. Other choices prepare when a picture asks for them.
    pub wishes: sack.Wishes = sack.Wishes {}
    pub active_samples: u32 = 1
    pub far_shadows: bool = true
    /// The first scene names darkness or flat lamps. Unused lighting families go behind loading.
    pub flat_lighting: bool = false
    pub flat_bounce: bool = false
    /// Generated sprite programs used by the first scene. Other catalog programs prepare last.
    pub glazes: Vec<u64> = []
    /// Solid kinds of all loaded models, also those not drawn yet. A caller without model hints prepares the usual eight.
    pub solid_first: Vec<u64> = [0,1,2,3,4,5,6,7]
    pub wants: Vec<PipelineWant> = []
    /// The host asks only whether this picture needs 3D, as it does in every frame of a flat game. Nothing is listed then, and
    /// a layer with a long list returns before it builds its specifications. What it says in `space` still counts.
    pub only_asks: bool = false
}

/// Whether the scene or a provided frame layer needs 3D, before the host chooses its loading path.
pub fn has_space(scene: sack.Scene) -> bool needs { Passes }

/// Adds a drawing specification once. Distinct names for the same complete specification still share one request.
pub fn Preparation.draw(mut p: Preparation, name: str, spec: gpu.GraphicsSpec, order: LoadOrder)

/// Adds a compute shader once, including its code and resource layout.
pub fn Preparation.compute(mut p: Preparation, name: str, shader: gpu.Shader, order: LoadOrder)

/// Builds this inventory in first-picture order into the device cache that drawing reads too.
pub fn Preparation.make(p: Preparation, mut g: gpu.Gpu) needs { gpu.Driver } fails { gpu.Error }

/// Requests absent pipelines in first-picture order, without creating any backend inputs yet.
pub fn Preparation.jobs(p: Preparation, g: gpu.Gpu) -> Vec<gpu.PipelineJob>

/// The same inventory up to a loading phase. Disabled choices remain outside loading-page readiness.
pub fn Preparation.jobs_through(p: Preparation, g: gpu.Gpu, last: LoadOrder) -> Vec<gpu.PipelineJob>

/// One owner-thread loading portion, shared by desktop fallback and web. A single driver call may exceed eight milliseconds.
pub fn prepare_turn(mut jobs: Vec<gpu.PipelineJob>, mut g: gpu.Gpu) -> u64 needs { gpu.Driver, gpu.PipelinePlanning, gpu.PipelineCompiler } fails { gpu.Error }

/// The common full-picture specification used by `Frame.cover` and preparation alike.
pub fn cover_spec(fragment: gpu.Shader, formats: [gpu.Format], blend: gpu.Blend = .Opaque, behind: bool = false) -> gpu.GraphicsSpec

/// Adds the same family that `Frame.glass_pipelines` draws, with unused mirrored choices left out of readiness.
pub fn Preparation.glass(mut p: Preparation, name: str, shader: gpu.Shader, order: LoadOrder)
```

## `renderer.blood`: The renderer: it turns a `sack.Scene` into a picture

```blood
/// Everything the renderer keeps between frames.
///
/// ```
/// let r = render.Renderer.open(mut g)?
/// r.add_model(mut g, "models/fox.glb", fox)?
/// r.draw(mut g, mut c, scene, picture)?
/// ```
pub struct Renderer {
    /// Collects the words of the menus for a host's voice. Off asks no UI to describe itself.
    pub read_aloud: bool = false
    /// The language of the menus, even while no voice reads them.
    pub language: str = "en"
    /// Text keys of visible sound captions, for a UI layer to translate.
    pub caption_keys: Vec<str> = []
    /// A UI layer translates captions, so a new key waits one picture for its own language.
    pub caption_ui: bool = false
    pub frame: Frame
    /// The name of a texture to show instead of the finished picture, such as `depth`. Empty shows the
    /// picture.
    pub show: str = ""
    /// Seconds since the start, for passes that move by themselves. Whoever draws sets it.
    pub time: f32 = 0.0
    /// The camera has jumped: this frame uses nothing of the last one. It is false again after `draw`.
    pub cut: bool = false
    /// The run has to give the same pictures every time, as one without a window does. Whoever draws sets it. See `Plan.exact`.
    pub exact: bool = false
    /// Draws every model whole, also far away. Only for whoever wants to compare.
    pub whole: bool = false
    /// Draws the finer form of a model wherever there is one, also where the simpler one would do. Only for whoever wants to compare.
    pub always_dense: bool = false
    /// Shows 2D images in whole pixels, for pixel art.
    pub pixel_art: bool = false
    /// Shifts the picture by a part of a pixel, for an antialiasing pass. As a share of the picture.
    pub jitter: math.Vec2 = math.Vec2.ZERO
    /// Bytes of models and images that one frame copies to the GPU, of what `bring_model` and
    /// `bring_image` took in. 8 MB, unless whoever draws changes it.
    pub copy_per_frame: u64 = 8388608
    /// Maximum side of a near sun-shadow map. Zero keeps the normal per-view size. Smaller maps keep every cascade.
    pub shadow_limit: u32 = 0
    // private state
}

/// Somebody who looks at the scene, and the part of the picture that is theirs.
@derive(Copy)
pub struct Viewer {
    /// Whole-window aspect for a live player camera. 0 keeps explicit/offscreen viewers fixed.
    pub window_aspect: f32 = 0.0
    pub eye: sack.Eye3
    /// In pixels: from the left, from the top, width and height.
    pub area: [u32; 4]
    /// Who it is. What is `hidden_from` them they do not see.
    pub player: Option<sack.Player> = .None
}

/// Builds the renderer without built-in 3D models. Pair with draw_flat and render.Flat2.
pub fn Renderer.open_flat(mut g: gpu.Gpu) -> Renderer needs { gpu.Driver } fails { gpu.Error }

/// Builds the renderer for 2D and 3D, including its built-in models.
pub fn Renderer.open(mut g: gpu.Gpu) -> Renderer needs { gpu.Driver } fails { gpu.Error }

/// Releases what the GPU does not own.
pub fn Renderer.close(move r: Renderer, g: gpu.Gpu) needs { gpu.Driver }

/// Shows a texture of the caller's wherever the scene names `path`. The caller keeps it alive.
pub fn Renderer.use_image(mut r: Renderer, path: str, t: gpu.Texture)

/// The images that passes asked for with `f.image` since the last call and nobody has brought. A host loads them
/// and hands them over with `bring_image`.
pub fn Renderer.take_wanted(mut r: Renderer) -> Vec<str>

/// The models and images that a scene names, and the images that the passes of the last `draw` could not show yet. A loading
/// page waits for these: see `sack.Awaited`.
pub fn Renderer.named(r: Renderer, scene: sack.Scene) -> Vec<str>
pub fn Renderer.has_image(r: Renderer, path: str) -> bool
pub fn Renderer.has_model(r: Renderer, path: str) -> bool

/// A texture of the last frame by its name, to read back in a test or a tool. Set `show` to the name
/// first, or a later pass may have used its memory again.
pub fn Renderer.texture(r: Renderer, name: str) -> Option<gpu.Texture>

/// Models that the last scene drew and nobody has added. Pink boxes stand in for them.
pub fn Renderer.missing(r: Renderer) -> Vec<str>

/// What is wrong with the scenes drawn so far, oldest first, each line once, at most 32: lights that light nothing, more
/// lamps than can shine, and settings that do not fit this card or this picture. A game without mistakes has none, so a
/// test can say `assert r.problems().is_empty()`.
pub fn Renderer.problems(r: Renderer) -> Vec<str>

/// Forgets the problems, for a tool that has shown them.
pub fn Renderer.clear_problems(mut r: Renderer)

/// Bytes on the card for the textures and buffers of the frame's passes, for all views together, including the shared far sun maps.
/// Models, images and shadow maps of other layers are not among them.
pub fn Renderer.memory(r: Renderer) -> u64

/// The passes of the last frame in their order, as text.
pub fn Renderer.plan(r: Renderer) -> str

/// What the last picture still lacked and what helps, in words, or nothing. A tool that saves one picture says so.
pub fn Renderer.unfinished(r: Renderer) -> str

/// Draws a scene into `picture`, which is `.Rgba8Srgb` and has `target`. The work is in `c` afterwards. With `scene.views` it has a part
/// for each of them.
pub fn Renderer.draw(mut r: Renderer, mut g: gpu.Gpu, mut c: gpu.Commands, scene: sack.Scene, picture: gpu.Texture) needs { gpu.Driver, Passes } fails { gpu.Error }

/// Draws a flat scene with the same renderer and passes, leaving out 3D preparation. 3D content is refused.
pub fn Renderer.draw_flat(mut r: Renderer, mut g: gpu.Gpu, mut c: gpu.Commands, scene: sack.Scene, picture: gpu.Texture) needs { gpu.Driver, Passes } fails { gpu.Error }

/// Draws a scene as several see it, each into their part of `picture`, such as two players side by side. The models, their poses and the
/// lamps are worked out once for all of them. The interface and all 2D things of the scene lie over the whole picture. A scene without
/// anything in 3D has one view, whoever looks.
///
/// Keep the order of the viewers from frame to frame: each place in the list has a past of its own.
pub fn Renderer.draw_views(mut r: Renderer, mut g: gpu.Gpu, mut c: gpu.Commands, scene: sack.Scene, picture: gpu.Texture, viewers: [Viewer]) needs { gpu.Driver, Passes } fails { gpu.Error }

/// The union for the provided layers. It does not consume loans or change a frame, and flat pictures ask for no 3D.
pub fn Renderer.preparation(r: Renderer, space: bool, wishes: sack.Wishes = sack.Wishes {}) -> Preparation needs { Passes }

/// Orders the inventory for the first scene, using loaded solid pieces and leaving unused flat lighting behind loading.
pub fn Renderer.preparation_for(r: Renderer, scene: sack.Scene) -> Preparation needs { Passes }

/// Prepares the provided layers in the device cache before drawing. Hosts schedule this inventory while loading; a tool can call this before its own drawing loop.
pub fn Renderer.prepare(mut r: Renderer, mut g: gpu.Gpu, space: bool) needs { gpu.Driver, Passes } fails { gpu.Error }

/// The host owns the inventory now. Cache misses wait while it prepares, instead of compiling in a draw.
/// First jobs are checked before planning a frame, so waiting advances no picture or layer clock.
pub fn Renderer.scheduled(mut r: Renderer, space: bool, first: Vec<gpu.PipelineJob> = [])

/// Takes programs first requested by a layer after the current picture. Add these to the host's late work.
pub fn Renderer.take_pipeline_requests(mut r: Renderer) -> Vec<gpu.PipelineJob>

/// A small loading picture using only the painter opened with this renderer.
pub fn Renderer.loading(mut r: Renderer, mut g: gpu.Gpu, mut c: gpu.Commands, target: gpu.Texture) needs { gpu.Driver } fails { gpu.Error }

/// Draws a scene into a new picture and reads it back: rows from the top, four sRGB bytes a pixel. It
/// waits for the GPU, so it is for tests and tools.
pub fn Renderer.snapshot(mut r: Renderer, mut g: gpu.Gpu, scene: sack.Scene, width: u32, height: u32) -> Vec<u8> needs { gpu.Driver, Passes } fails { gpu.Error }

/// What one pass costs.
pub struct PassTime {
    pub name: str
    /// Recording it, in milliseconds.
    pub cpu_ms: f32
    /// Running it on the GPU, in milliseconds.
    pub gpu_ms: f32
}

/// Measures every pass of a scene. SDL reads no GPU clocks, so each pass runs alone: once, and then
/// `repeats` more times in one list. The difference, divided by `repeats`, is the pass without the cost
/// of handing it over. The result is the median of five such pairs. Other programs that use the GPU add
/// to it.
///
/// Three rows are not passes. `(gather)` is the CPU's work before them. `(all)` is every pass of one frame
/// after another, measured the same way, so it should be near the sum of the others. `(empty)` is how long
/// the program waits for a list with nothing in it, which is what the subtraction takes out.
///
/// With `viewers` it measures a picture with several views. The passes of the second one are called `opaque (2)` and so on. A row
/// `(together)` is laying their pictures into one, with what lies over all of them, and `(all)` holds it too.
pub fn Renderer.measure(mut r: Renderer, mut g: gpu.Gpu, scene: sack.Scene, picture: gpu.Texture, repeats: u32 = 8, viewers: Vec<Viewer> = []) -> Vec<PassTime> needs { gpu.Driver, Passes } fails { gpu.Error }

/// GPU milliseconds of one whole frame, without the tables that are made once. One frame is recorded `repeats` times in
/// one list, so handing it over hardly counts. It is a single run: take several, and the lower quartile of them when
/// other programs use the card, because they can only make a run longer. With `viewers` it is a frame with several views.
pub fn Renderer.measure_frame(mut r: Renderer, mut g: gpu.Gpu, scene: sack.Scene, picture: gpu.Texture, repeats: u32 = 4, viewers: Vec<Viewer> = []) -> f32 needs { gpu.Driver, Passes } fails { gpu.Error }

/// The words collected in the last picture. A host asks only while `read_aloud` is true.
pub fn Renderer.take_reading(mut r: Renderer) -> sack.OnScreen

/// Caption texts translated by the UI in the last picture. Empty when nobody asked for them.
pub fn Renderer.take_caption_words(mut r: Renderer) -> Vec<(str, str)>
```

## `shaders.blood`: `shaders`

```blood
/// `card_vs` of `shaders/card.slang`.
pub fn card_vs() -> gpu.Shader

/// `band_vs` of `shaders/card.slang`.
pub fn band_vs() -> gpu.Shader

/// `card_fs` of `shaders/card.slang`.
pub fn card_fs() -> gpu.Shader

/// `card_leaves_fs` of `shaders/card.slang`.
pub fn card_leaves_fs() -> gpu.Shader

/// `card_sends_fs` of `shaders/card.slang`.
pub fn card_sends_fs() -> gpu.Shader

/// `combine_fs` of `shaders/combine.slang`.
pub fn combine_fs() -> gpu.Shader

/// `cover_vs` of `shaders/cover.slang`.
pub fn cover_vs() -> gpu.Shader

/// `sky_fs` of `shaders/cover.slang`.
pub fn sky_fs() -> gpu.Shader

/// `cut_shadow_fs` of `shaders/cut_shadow.slang`.
pub fn cut_shadow_fs() -> gpu.Shader

/// `energy_cs` of `shaders/energy.slang`.
pub fn energy_cs() -> gpu.Shader

/// `environment_cs` of `shaders/environment.slang`.
pub fn environment_cs() -> gpu.Shader

/// `flat_vs` of `shaders/flat.slang`.
pub fn flat_vs() -> gpu.Shader

/// `flat_fs` of `shaders/flat.slang`.
pub fn flat_fs() -> gpu.Shader

/// `flat_mask_fs` of `shaders/flat.slang`.
pub fn flat_mask_fs() -> gpu.Shader

/// `flat_lit_fs` of `shaders/flat_lit.slang`.
pub fn flat_lit_fs() -> gpu.Shader

/// `given_fs` of `shaders/given.slang`.
pub fn given_fs() -> gpu.Shader

/// `glass_fs` of `shaders/glass.slang`.
pub fn glass_fs() -> gpu.Shader

/// `paint_vs` of `shaders/paint.slang`.
pub fn paint_vs() -> gpu.Shader

/// `paint_fs` of `shaders/paint.slang`.
pub fn paint_fs() -> gpu.Shader

/// `paint_mask_fs` of `shaders/paint.slang`.
pub fn paint_mask_fs() -> gpu.Shader

/// `paint_lit_fs` of `shaders/paint_lit.slang`.
pub fn paint_lit_fs() -> gpu.Shader

/// `puff_vs` of `shaders/puff.slang`.
pub fn puff_vs() -> gpu.Shader

/// `puff_fs` of `shaders/puff.slang`.
pub fn puff_fs() -> gpu.Shader

/// `shaped_vs` of `shaders/shapes.slang`.
pub fn shaped_vs() -> gpu.Shader

/// `shaped_shadow_vs` of `shaders/shapes.slang`.
pub fn shaped_shadow_vs() -> gpu.Shader

/// `show_fs` of `shaders/show.slang`.
pub fn show_fs() -> gpu.Shader

/// `show_layers_fs` of `shaders/show_layers.slang`.
pub fn show_layers_fs() -> gpu.Shader

/// `rigid_vs` of `shaders/solid.slang`.
pub fn rigid_vs() -> gpu.Shader

/// `bent_vs` of `shaders/solid.slang`.
pub fn bent_vs() -> gpu.Shader

/// `rigid_shadow_vs` of `shaders/solid.slang`.
pub fn rigid_shadow_vs() -> gpu.Shader

/// `bent_shadow_vs` of `shaders/solid.slang`.
pub fn bent_shadow_vs() -> gpu.Shader

/// `solid_fs` of `shaders/solid_light.slang`.
pub fn solid_fs() -> gpu.Shader

/// `cut_fs` of `shaders/solid_light.slang`.
pub fn cut_fs() -> gpu.Shader

/// `whole_cut_fs` of `shaders/solid_light.slang`.
pub fn whole_cut_fs() -> gpu.Shader

/// `veil_fs` of `shaders/solid_light.slang`.
pub fn veil_fs() -> gpu.Shader

/// `whole_fs` of `shaders/solid_light.slang`.
pub fn whole_fs() -> gpu.Shader

/// `lit_solid_fs` of `shaders/solid_small.slang`.
pub fn lit_solid_fs() -> gpu.Shader

/// `lit_cut_fs` of `shaders/solid_small.slang`.
pub fn lit_cut_fs() -> gpu.Shader

/// `surface_solid_fs` of `shaders/solid_small.slang`.
pub fn surface_solid_fs() -> gpu.Shader

/// `surface_cut_fs` of `shaders/solid_small.slang`.
pub fn surface_cut_fs() -> gpu.Shader

/// `tone_fs` of `shaders/tone.slang`.
pub fn tone_fs() -> gpu.Shader
```

## `shapes.blood`: Sparse shapes, shared by every copy of a model

```blood
/// What a shape adds at weight 1. `weight` indexes `Model.shape_weights`.
pub struct Shape { pub weight: u32, pub changes: Vec<ShapeChange> = [] }

/// A change before skinning. The tangent's handedness stays as it was.
@derive(Copy)
pub struct ShapeChange {
    pub vertex: u32
    pub pos: math.Vec3 = math.Vec3.ZERO
    pub normal: math.Vec3 = math.Vec3.ZERO
    pub tangent: math.Vec3 = math.Vec3.ZERO
}

/// The unused fourth word of `Instance.more`. Zero for an ordinary model; otherwise a row in `World.joints`.
pub const SHAPES_AT: u64 = 35

/// The ordinary vertex program stays unchanged for models without shapes.
pub fn model_vertex(bends: bool, shapes: bool) -> gpu.Shader

/// The same shape path for the sun, every lamp, and a view from above.
pub fn shadow_vertex(bends: bool, shapes: bool) -> gpu.Shader

/// CPU reference: adds every shape before any bone matrix, without limiting the weights.
pub fn Part.shaped(p: Part, weights: [f32], vertex: u32) -> ShapeChange

/// Binds the shape attributes explicitly. Vertex IDs have different base-vertex rules on the three backends.
pub fn World.bind_model(w: World, mut p: gpu.RenderPass, bends: bool, shapes: bool, visible: gpu.Buffer) needs { gpu.Driver }
```

## `steps.blood`: Which simpler version of its model each copy shows: a step, 0 for the whole model

```blood
/// The box of a map of the sun in the world, for a layer that draws into the maps by itself.
@derive(Copy)
pub struct SunBox {
    /// The middle of its near side, which is where depth 0 is. `toward` is the way the light goes.
    pub middle: math.Vec3
    pub right: math.Vec3
    pub up: math.Vec3
    pub toward: math.Vec3
    /// Half its width, and how deep it is.
    pub half: f32
    pub deep: f32
    /// Nothing in a ball asks a coarser map when the ball stays this far away from the sides and from the far end.
    pub rim: f32
}

/// The box of map `part`.
pub fn Shadows.box_of(s: Shadows, part: u64) -> SunBox
```

## `thin.blood`: How a cut-out picture keeps its thickness in its smaller copies

```blood
/// What a material needs to be cut out as thick far away as near.
@derive(Copy)
pub struct Thin {
    /// What the picture's own alpha is tested against in its copies, from mip 1 to mip 14, 8 bits each. The last two of
    /// the 16 say how much of what is let through also passes a stricter test: halfway to 1, and at 1. A copy whose colour
    /// has an alpha below 1 is tested so, and leaves with soft edges get thinner while they fade out.
    pub cuts: [u32; 4] = [0; 4]
    /// The share of the picture that is let through over its mean alpha. So far away that a pixel holds leaves and gaps
    /// alike, a pixel is drawn as often as its alpha times this. 0 for a picture that is whole or empty: that has no gaps.
    pub dots: f32 = 0.0
    /// Width and height of the colour picture, 16 bits each.
    pub sides: u32 = 0
}
```

## `view.blood`: Where the picture is seen from, and the parts of the view that the sun's shadow maps cover

```blood
/// Metres to the nearest thing a picture shows. There is no farthest one: depth is `NEAR / distance`, so
/// anything that draws with the same rule can share the engine's depth, such as `engine/vgeo`.
pub const NEAR: f32 = 0.05

/// The camera and light of one frame. Every shader reads it as `frame`, which `pass.slangh` describes.
@derive(Copy)
pub struct View {
    pub to_clip: math.Mat4 = math.Mat4.IDENTITY
    /// Without jitter. Last frame's never has any.
    pub to_clip_now: math.Mat4 = math.Mat4.IDENTITY
    pub to_clip_last: math.Mat4 = math.Mat4.IDENTITY
    pub from_clip: math.Mat4 = math.Mat4.IDENTITY
    pub to_view: math.Mat4 = math.Mat4.IDENTITY
    pub eye: math.Vec3 = math.Vec3.ZERO
    pub eye_last: math.Vec3 = math.Vec3.ZERO
    pub fov: f32 = 1.0
    /// The size the scene is drawn at.
    pub width: u32 = 1
    pub height: u32 = 1
    /// The size of the finished picture. It is the larger one when `Plan.scale` is below 1.
    pub picture_width: u32 = 1
    pub picture_height: u32 = 1
    /// Added to the mip level of every texture of a model.
    pub mip_bias: f32 = 0.0
    /// How far this frame's picture is shifted, as a share of the picture. An antialiasing pass sets it.
    pub jitter: math.Vec2 = math.Vec2.ZERO
    /// `Plan.gathers`.
    pub gathers: bool = false
    pub time: f32 = 0.0
    /// The scene's own picture time, in seconds. Kept in f64 so wave phases can be reduced before upload.
    pub game_time: f64 = 0.0
    pub dt: f32 = 0.0
    pub sun: Option<Sun> = .None
    pub sky: sack.Sky = sack.Sky {}
    /// What `hdr` is multiplied by, now and one frame ago.
    pub exposure: f32 = 1.0
    pub exposure_last: f32 = 1.0
    /// What a glow of 1 adds to `hdr`: `Scene.exposure`. The camera's own adapting leaves out what glows.
    pub glow: f32 = 1.0
    /// `Scene.adapts`. Off, no pass may change the exposure by itself either.
    pub adapts: bool = true
    pub frame: u32 = 0
    /// It stays the same from frame to frame, and no other view of any renderer has it. For what a layer keeps of a view. What it knows of
    /// the models goes by `World.number`, because all views of a renderer show the same ones.
    pub number: u64 = 0
    /// How many frames in a row have shown this place: 0 on the first one, after a cut, and after a picture that a game had faded to
    /// black. A pass that builds something up over frames gives the past no more weight than it has.
    pub seen: u32 = 0
    /// False on the first frame and after a cut or a new size: what was kept is then of no use.
    pub steady: bool = false
    pub lights: u32 = 0
    /// The maps of the sun that this view has, or had when there was one.
    pub shadows: Shadows = Shadows {}
    /// One bit for each player who looks. What is `hidden_from` one of them its camera leaves out.
    pub hides: u32 = 0
    /// `Plan.draws_dense`.
    pub draws_dense: bool = false
    /// The largest distance between a dense surface in this scene and its coarse mesh, in metres in the world. Light leaves that much room.
    pub shape_error: f32 = 0.0
    /// The place of its camera in `World.looks`. The maps of its sun follow, one for each of `PARTS`, and then `above`.
    pub look: u32 = 0
    /// World to the clip space of the texture `above`, when a layer has asked for it with `Plan.from_above`. Depth is ordinary: 0 at the top.
    pub above: Option<math.Mat4> = .None
}

/// Texels along one side of the texture `above`.
pub const ABOVE_SIDE: u32 = 512

/// Half its side in metres, and how far it reaches over the camera and below it.
pub const ABOVE_HALF: f32 = 24.0

/// Light from very far away.
@derive(Copy)
pub struct Sun {
    /// The way it shines.
    pub toward: math.Vec3
    /// Linear, on a surface that faces it.
    pub light: math.Vec3
    pub shadow: bool = true
    /// Fog that thins out upward and takes a part of it on the way to things.
    pub fog: SunFog = SunFog {}
}

/// What fog leaves of the sun: `exp(-depth * exp(-(y - base) / height))` at the height `y`. `sun_left` in `pass.slangh` is the same.
@derive(Copy)
pub struct SunFog {
    /// The optical depth of the fog between the sun and its base, along the way of the light. 0 is no fog.
    pub depth: f32 = 0.0
    pub base: f32 = 0.0
    /// The height over which it thins out by a factor of e.
    pub height: f32 = 1.0
}

/// The share of the sun's light that gets down to a height.
pub fn SunFog.left(f: SunFog, y: f32) -> f32

/// A perspective view whose depth is `near / distance`: 1 at the near plane, and 0 infinitely far away.
pub fn perspective(fov: f32, aspect: f32, near: f32) -> math.Mat4

/// The view of a scene, following `last`.
pub fn View.of(scene: sack.Scene, width: u32, height: u32, last: View, now: Moment) -> View

/// What a frame knows besides its scene.
@derive(Copy)
pub struct Moment {
    /// Whole-window aspect for an explicitly supplied primary eye. 0 keeps secondary/offscreen cameras fixed.
    pub window_aspect: f32 = 0.0
    /// Seconds since the start.
    pub time: f32 = 0.0
    /// The camera jumped, so last frame's textures are of no use.
    pub cut: bool = false
    pub jitter: math.Vec2 = math.Vec2.ZERO
    /// The size of the finished picture, when the scene is drawn at another one.
    pub picture_width: u32 = 0
    pub picture_height: u32 = 0
    pub mip_bias: f32 = 0.0
    pub gathers: bool = false
    /// What the layers made of the light from far away. Without it the scene says.
    pub outside: Option<Outside> = .None
    /// Another camera than the scene's, for a picture with several.
    pub eye: Option<sack.Eye3> = .None
    /// See `View.hides`.
    pub hides: u32 = 0
}

/// The numbers of `Frame` in `pass.slangh`, in its order.
pub fn View.numbers(v: View) -> Vec<f32>

/// The planes around what a matrix shows. A point is inside when `dot(n, p) + d >= 0` for all.
@derive(Copy)
pub struct Planes { pub all: [math.Vec4; 6] }
pub fn Planes.of(m: math.Mat4) -> Planes

/// Whether any of a ball may be inside.
pub fn Planes.touch(p: Planes, at: math.Vec3, radius: f32) -> bool

/// How many parts of the view have a shadow map of their own.
pub const PARTS: u64 = 4

/// Texels along one side of a shadow map. A view that has a small part of the picture gets half of it: see `map_side_for`.
pub const MAP_SIDE: u32 = 2048

/// Metres from the camera to where shadows end.
pub const SHADOW_REACH: f32 = 80.0

/// The sun's shadow maps for one view.
@derive(Copy)
pub struct Shadows {
    /// World to the clip space of each map. Depth is ordinary here: 0 near the sun.
    pub to_clip: [math.Mat4; 4] = [math.Mat4.IDENTITY; 4]
    pub ends: [f32; 4] = [0.0; 4]
    /// The size of one texel in metres.
    pub texels: [f32; 4] = [1.0; 4]
    /// How deep each map is along the light, in sides of the map.
    pub deep: [f32; 4] = [1.0; 4]
    /// Texels along one side of each map.
    pub side: u32 = MAP_SIDE
}

/// Fits the maps to the view. `nearest` and `farthest` are how far the scene reaches along the light,
/// measured from the origin, so that a thing behind the camera still casts its shadow.
///
/// Each part is a ball around its piece of the view, so its size does not change when the camera turns,
/// and it moves in whole texels. The edges of shadows therefore stand still.
pub fn Shadows.fit(v: View, sun: Sun, nearest: f32) -> Shadows

/// The numbers of `Shadows` in `shadow.slangh`, in its order.
pub fn Shadows.numbers(s: Shadows) -> Vec<f32>
```

## `world.blood`: The models, materials and lights of a frame in GPU buffers, and which of them each view shows

```blood
/// Words in one instance. `solid.slang` describes them.
pub const INSTANCE_WORDS: u64 = 40

/// One part of a model in the shared buffers, with all that a draw needs.
@derive(Copy)
pub struct Piece {
    pub first_index: u32
    pub indices: u32
    pub base_vertex: i32
    /// Its row in the material buffer.
    pub material: u32
    pub bends: bool
    pub shapes: bool = false
    pub two_sided: bool
    /// 0 solid, 1 cut out, 2 faded, 3 glass.
    pub mode: u32
    /// Where a cut-out begins, or the share of light that passes glass.
    pub cutoff: f32
    pub thin: Thin
    pub alpha: f32
    pub scale: math.Vec2
    pub offset: math.Vec2
    /// Colour, roughness and metallic, normal, glow and occlusion.
    pub maps: [gpu.Texture; 5]
    /// Its material from far away.
    pub mean: Mean = Mean {}
}

/// What `cut_shadow_fs` needs to know of a cut-out piece, as uniform 0 of the fragment shader.
pub fn Piece.cut_numbers(x: Piece) -> Vec<f32>

/// Whether it is drawn over the solid things, and not among them.
pub fn Piece.see_through(x: Piece) -> bool

/// A model that is gone, because its file changed and number `by` has taken its place. Its pieces are still in
/// `World.pieces`, for whoever kept something about them, and their pictures are released.
@derive(Copy)
pub struct Replaced { pub model: u64, pub by: u64, pub first: u64, pub count: u64 }

/// A run in the list of visible instances. The last `mirrored` of them are mirrored, so what the camera sees of them has to
/// be drawn with `gpu.GraphicsSpec.mirrored`. The runs of the shadow maps do not tell, because those show both sides.
@derive(Copy)
pub struct Run { pub first: u32 = 0, pub count: u32 = 0, pub mirrored: u32 = 0 }

/// Some copies of one model that a look draws, all of them with the same pieces.
@derive(Copy)
pub struct Drawn {
    pub model: u64
    /// The pieces to draw, in `World.pieces`. They are the look's own choice: go by them and not by `World.pieces_of`, which has all that
    /// the model has.
    pub first_piece: u64
    pub pieces: u64
    /// Where the copies are in `World.visible`.
    pub run: Run
    /// These copies change from one version of the model to another, and only a part of their pixels shows this one. So they need a
    /// shader that leaves pixels out, as cut-outs do.
    pub changes: bool = false
    // private state
}

/// Where a look draws.
@derive(Copy)
pub enum Canvas {
    /// The textures of its view: `depth`, `surface` and the others.
    View
    /// A layer of `shadow`, the maps of the sun for its view.
    Shadow
    /// The texture `above`, what stands around a camera as seen from straight above.
    Above
    /// A texture that a layer keeps by itself, such as the one with the shadow maps of lamps.
    Own(gpu.Texture)
}

/// Somebody who looks at the scene: a camera or a shadow map. It draws what it touches, and says how large that is on its canvas.
@derive(Copy)
pub struct Look {
    /// World to clip space for what it draws. A camera's has the shift of antialiasing in it.
    pub to_clip: math.Mat4
    /// What it touches lies inside of these.
    pub planes: Planes
    /// Where it stands, and the way it looks. A map of the sun has no place, and stands at the camera whose shadows it holds.
    pub eye: math.Vec3
    pub toward: math.Vec3
    /// Depth is 1 near by and 0 endlessly far away, as for every camera. In a shadow map it is 0 at the light and 1 at the far end.
    pub reversed: bool = false
    pub canvas: Canvas
    pub layer: u32 = 0
    /// Its part of the canvas in texels: from the left, from the top, width and height.
    pub area: [u32; 4]
    /// It draws nothing in this frame, such as a map of a sun that is not there.
    pub idle: bool = false
    /// An Own shadow map was cleared for the first frame of a new round. A layer with static geometry
    /// draws all of it then; later frames of that round add only the engine's model slices.
    pub cleared: bool = false
    /// One bit for each player. What is `hidden_from` one of them is not drawn.
    pub hides: u32 = 0

    // private state
}

/// Whether an instance, `INSTANCE_WORDS` of `World.words`, may have another pose in each frame. A model with joints that
/// nobody bends has rows too, and they never change.
pub fn is_bent(words: [u32]) -> bool

/// The shape of a grid of fog before the camera. The part `s` of its depth, from 0 to 1, is `reach * (exp(steep * s) - 1) / (exp(steep) - 1)`
/// metres away along the ray through a pixel.
@derive(Copy)
pub struct FogGrid {
    /// Cells.
    pub across: u32
    pub down: u32
    pub deep: u32
    pub reach: f32
    pub steep: f32
    /// Detail in smoke, in inverse metres. Zero leaves the source densities unchanged.
    pub detail: f32 = 2.6
}

/// Light shared by the fog grid and smoke cards. The cloud map lies on the ground around `middle`.
@derive(Copy)
pub struct SmokeLight {
    pub clouds: gpu.Texture
    pub middle: math.Vec2
    pub reach: f32
    /// Sunlight outside the map, or 0 when there are no clouds.
    pub outside: f32
    /// Mean light from all around, times the view's exposure.
    pub ambient: math.Vec3
}

/// Smoke in the cells of a `FogGrid`, as two volumes. They may have fewer cells than it.
@derive(Copy)
pub struct Smoke {
    /// The share of light that it scatters in each metre, in red, green and blue, and the share that it takes.
    pub media: gpu.Texture
    /// Light that it gives off in each metre, as a material's `glow` counts it, and the share of the sun that gets through it to the cell.
    pub glow: gpu.Texture
}

/// How fog is lit that lies farther away than a layer shows it.
@derive(Copy)
pub struct FarFog {
    /// The mean light from all sides, in candela for each square metre.
    pub around: math.Vec3
    /// How many metres from the camera the layer goes.
    pub reach: f32
}

/// What the GPU knows of the scene. Later passes read the buffers.
pub struct World {
    /// 32 bytes a vertex: position, texture place, folded normal, tangent.
    pub vertices: gpu.Buffer
    /// 8 bytes a vertex, at the same places: four joints and four weights.
    pub bends: gpu.Buffer
    /// Two words per vertex: first sparse row and change count. Allocated only for models with shapes.
    pub shape_ranges: Option<gpu.Buffer> = .None
    /// Three rows per changed vertex and shape: position and weight slot, normal, tangent.
    pub shape_words: Option<gpu.Buffer> = .None
    /// `u32`, from each piece's own first vertex.
    pub indices: gpu.Buffer
    /// 96 bytes a material.
    pub materials: gpu.Buffer
    /// 160 bytes an instance, those of one model side by side.
    pub instances: gpu.Buffer
    /// The copies that each look touches, one `u32` each: the place in `instances` in the lower 24 bits. `drawn_by` says where those
    /// of a model are.
    pub visible: gpu.Buffer
    /// Three rows a joint: the rest pose, then this frame's, then last frame's.
    pub joints: gpu.Buffer
    /// 64 bytes a light. The sun with the shadow is not among them.
    pub lights: gpu.Buffer
    /// Which of the lamps reach which place of the view, when a layer such as `engine/light` works that out.
    pub lists: Option<LampLists> = .None
    /// Light for see-through models, when a layer has better light than the renderer.
    pub glass_light: Option<GlassLight> = .None
    /// The light that smooth surfaces mirror in `ambient`, before the surface takes its share, when a layer has put something else
    /// there than the whole sky. Whoever shows real mirror images takes this out, and no more.
    pub in_mirrors: Option<gpu.Texture> = .None
    /// Borrowed irradiance for secondary hits, valid only during this frame. No second field is built.
    pub bounced_light: Option<BouncedLight> = .None
    /// Shadow maps of lamps, when a layer has some.
    pub lamp_maps: Option<LampMaps> = .None
    /// Haze and fog before the camera, for see-through things. A layer fills it at `.Air`, and `veil.slangh` reads it.
    pub veil: Option<gpu.Texture> = .None
    /// Set by a layer that draws the balls of fog near the camera itself: see `Cards.near_puffs`.
    pub far_fog: Option<FarFog> = .None
    /// The grid of fog that a layer lights at `.Air`, when it takes smoke from others. It says so at `.Prepare`.
    pub fog_grid: Option<FogGrid> = .None
    /// That smoke, for the view that is drawn now. Whoever has some sets it before `.Air`.
    pub smoke: Option<Smoke> = .None
    /// Cloud shade and mean sky light for smoke cards, set beside `fog_grid`.
    pub smoke_light: Option<SmokeLight> = .None
    /// The mean light at points in the air before the camera, when a layer works it out. Whoever wants it says so at `.Prepare`,
    /// and reads it at `.Air` with `around_before` of `veil.slangh`.
    pub around: Option<gpu.Texture> = .None
    pub wants_around: bool = false
    /// No other world of this device has the same. A layer that keeps something about the models looks at it, because a
    /// second renderer counts its models from the start again.
    pub number: u64
    /// Models are on their way into the buffers in this frame, so nothing can be read back before the next one.
    pub filling: bool = false
    /// All that is on its way are simpler versions of models that are there. No picture changes by that so far that anybody sees it.
    pub refining: bool = false
    pub pieces: Vec<Piece> = []
    /// Everybody who looks at the scene in this frame. `View.look` says where those of a view begin.
    pub looks: Vec<Look> = []
    /// Instances and lights in this frame.
    pub count: u64 = 0
    pub light_count: u64 = 0
    /// How many of the instances are mirrored: those with an odd number of axes along which their size is below 0.
    pub mirrored: u64 = 0
    /// The shadows from 80 metres on, shared by every view.
    far: Far = Far {}

    /// Every model that was replaced so far, in order. A layer that keeps something about models remembers how many of these
    /// it has seen, and forgets what it knows of the others.
    pub replaced: Vec<Replaced> = []
    /// Memory for uploads, which stays from frame to frame. A pass that sends something calls `World.make_room`, queues
    /// into this, and ends with `flush`.
    pub staging: gpu.Staging

    // One frame's numbers. They stay between frames, so no frame allocates.
    /// What `instances` holds, `INSTANCE_WORDS` each.
    pub words: Vec<u32> = []
    /// See `Renderer.whole`.
    whole: bool = false
    /// What `lights` holds, 16 words each. The first `light_count` are physical lamps;
    /// point lamps may address zero-strength source-body records behind them.
    pub light_words: Vec<u32> = []
    /// `Id.key` of the entity that has each of them, or 0. Their places change whenever a lamp comes or goes.
    pub light_owners: Vec<u64> = []
    /// The models that became whole since the last frame in 3D, each with its triangles in memory. A pass that needs them
    /// takes them with `std.mem.take` and ends with `World.give_back`. Whoever comes later asks `World.read_back`.
    pub arrived: Vec<Whole> = []
    /// The ball around each instance: its middle, and its radius in `w`.
    pub balls: Vec<math.Vec4> = []
    /// Bounds lent by layers for the sun's near and far maps.
    pub shadow_casters: Vec<ShadowCaster> = []
    // private state
}

pub fn World.open(mut g: gpu.Gpu) -> World needs { gpu.Driver } fails { gpu.Error }

/// Releases what the GPU does not own.
pub fn World.close(move w: World, g: gpu.Gpu) needs { gpu.Driver }

/// Whether a model of this name is on the GPU.
pub fn World.has(w: World, name: str) -> bool

/// The box around a model at rest, in its own space. `.None` while it is not here.
pub fn World.box_of(w: World, name: str) -> Option<math.Aabb>

/// The place in the last frame's instances of the copy that stands at `slot` now. `.None` when it was not there, or when
/// nobody can say which one it was: a copy without a key that jumped, or that is as close to another one's old place.
pub fn World.before(w: World, slot: u64) -> Option<u64>

/// What a look draws, model after model. What it does not touch is not there.
pub fn World.drawn_by(w: World, look: u64) -> [Drawn] from

/// How many models are on the GPU.
pub fn World.models(w: World) -> u64

/// A model that the last scene shows and that is still on its way, from the disk or to the card, or `.None`.
pub fn World.awaits(w: World) -> Option<str>

/// Solid shader kinds of every loaded model, including its levels, whether or not a scene shows it yet.
pub fn World.solid_kinds(w: World, mirrored: bool = false) -> [u64] from

/// A loaded model has joints, including an older version still used by a pose.
pub fn World.has_bending(w: World) -> bool

/// A loaded model changes its shape.
pub fn World.has_shapes(w: World) -> bool

/// A loaded model contains glass.
pub fn World.has_panes(w: World) -> bool

/// A loaded model contains glass or faded material.
pub fn World.has_transparency(w: World) -> bool

/// A loaded model has a clustered form.
pub fn World.has_dense(w: World) -> bool

/// A thing in words by which an author finds it: "the model `crate` of the entity 3v0". `words` are the `INSTANCE_WORDS` that
/// `World.words` has for it, or had in a frame before.
pub fn World.called(w: World, words: [u32]) -> str

/// An entity by the key that `scene.model` or a lamp got, as `Id.label` writes it.
pub fn entity_name(key: u64) -> str

/// The first instance that is bent in another way than in the last frame, or `.None` while every pose is as it was. It takes
/// longer the more joints there are, so ask only when it matters.
pub fn World.bends_anew(w: World) -> Option<u64>

/// The pieces of a model: the first, and how many.
pub fn World.pieces_of(w: World, model: u64) -> (u64, u64)

/// Copies that a look draws.
pub fn World.shown_in(w: World, look: u64) -> u64

/// Works out this frame's instances, lights, shadow maps and what each look draws, and sends them to the GPU. Each view gets the place
/// of its looks and its shadow maps.
pub fn World.gather(mut w: World, mut g: gpu.Gpu, mut c: gpu.Commands, scene: sack.Scene, mut views: Vec<View>, listed: bool = false, lamp_bodies: bool = false) needs { gpu.Driver } fails { gpu.Error }

/// Whether the instance at this place is mirrored. An entry of `visible` does as well.
pub fn World.is_mirrored(w: World, i: u32) -> bool

/// Makes sure that `staging` takes `bytes` before its next `flush`. Each upload may begin with a gap of 512 bytes.
pub fn World.make_room(mut w: World, mut g: gpu.Gpu, bytes: u64) needs { gpu.Driver } fails { gpu.Error }
```
