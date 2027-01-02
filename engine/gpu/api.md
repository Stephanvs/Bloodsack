# API of `gpu`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

The engine's own GPU contract. The comment in [`package.blood`](package.blood) says how to begin. These are the 62 types and 136
functions of the package, in the namespace `gpu`.

| File | What it holds |
|---|---|
| `building` | Main-thread plans, a narrow stateless compiler, and publication in the device cache |
| `checked` | Finding mistakes before the driver does, in words that say what to do |
| `commands` | Recording work for the GPU: uploads, compute passes and render passes |
| `device` | The GPU: the resources it owns, and the ways data gets out of it |
| `driver` | What a backend implements |
| `losing` | Pretending that the card is lost, to test what comes after |
| `memory` | A GPU that draws nothing |
| `rays` | Rays that the card itself answers |
| `readback` | Reading from the GPU in every frame, a few frames late and without waiting |
| `shaders` | `shaders` |
| `staging` | Moving data to the GPU |
| `submission` | A lazy CPU receipt for work handed to the driver |
| `summed` | One number for all that a program sends to the card, to prove that a change of the code changes nothing |
| `types` | What resources and pipelines are made of |

## `building.blood`: Main-thread plans, a narrow stateless compiler, and publication in the device cache

```blood
/// A pending loading job, rather than a graphics fault. A host keeps its last complete picture meanwhile.
pub const PIPELINE_WAIT: str = "its pipeline is still being prepared"

/// While a host prepares in the background, cache misses return `PIPELINE_WAIT` instead of compiling in a draw.
pub fn Gpu.defer_pipelines(mut g: Gpu, on: bool)

/// A complete immutable pipeline request, with no resources or command lists.
pub enum PipelineCode { Drawing(GraphicsSpec), Computing(Shader) }

/// What a stateless compiler returned. A backend gives these numbers meaning when it publishes on the owner thread.
@derive(Copy)
pub struct CompiledPipeline { pub result: i32 = 0, pub raw: u64 = 0, pub other: u64 = 0 }

/// Counts cache misses after the host has shown its first picture, including waits for exactly-running jobs.
pub fn Gpu.count_pipeline_misses(mut g: Gpu, on: bool)

/// Cache misses since this device began showing completed pictures. A complete inventory keeps this at zero.
pub fn Gpu.pipeline_misses(g: Gpu) -> u64

/// Names of programs requested by drawing since the last call while miss counting was on. Hosts report each name once.
pub fn Gpu.take_unprepared(mut g: Gpu) -> Vec<str>

/// Whether a worker is inside the compiler for this exact specification.
pub fn Gpu.compiling(g: Gpu, code: PipelineCode) -> bool

/// A backend without worker compilation leaves the actual creation to publication in a loading turn.
pub layer ImmediateCompiler: PipelineCompiler { fn compile(_words: [u64]) -> CompiledPipeline { CompiledPipeline {} } }

/// Main-thread planning and publication. A plan owns every C input until `finish`, including when discarded.
pub service PipelinePlanning default ImmediatePlans {
    fn plan(device: u64, code: PipelineCode) -> Vec<u64> fails { Error };
    fn finish(device: u64, code: PipelineCode, words: [u64], answer: CompiledPipeline, discard: bool) -> u64 fails { Error };
}

/// The ordinary path for simulators, SDL and the web: a small number of full requests per loading turn.
pub layer ImmediatePlans: Driver, PipelinePlanning needs { Driver }

/// An immutable request for a still-open device. It owns no handle yet.
pub struct PipelineJob {
    // private state
}

/// A backend's immutable C inputs. Compile it, or cancel it on the owner thread before the device closes.
pub linear struct PipelinePlan {
    // private state
}

/// A completed plan, not yet published. Publish it or close it on the owner thread.
pub linear struct BuiltPipeline {
    // private state
}

/// Takes a request for the device. Preparing its C inputs stays on the owner thread.
pub fn Gpu.pipeline_job(g: Gpu, code: PipelineCode) -> PipelineJob

/// Whether two jobs request the same complete program on the same device, regardless of a layer's name for it.
pub fn PipelineJob.same(j: PipelineJob, other: PipelineJob) -> bool

/// Whether this device already has a worker plan for the exact request.
pub fn PipelineJob.is_planned(j: PipelineJob, g: Gpu) -> bool

/// A prepared handle or a retained drawing-site diagnostic both finish a loading request.
pub fn PipelineJob.is_ready(j: PipelineJob, g: Gpu) -> bool

/// Runs a loading request through the current owner-thread driver, retaining its original error for drawing.
/// A driver above the ordinary planner, such as a browser driver, must not be bypassed by that planner's older scope.
/// False means an asynchronous backend is still preparing it. The next loading turn retries the same complete request.
pub fn Gpu.prepare_job(mut g: Gpu, j: PipelineJob) -> bool needs { Driver }

/// Whether this complete request is in the device cache already.
pub fn Gpu.has_pipeline(g: Gpu, code: PipelineCode) -> bool

/// Prepares all C inputs on the owner thread. The backend retains their lifetime until publication or cancellation.
pub fn PipelineJob.plan(j: PipelineJob) -> PipelinePlan needs { PipelinePlanning } fails { Error }

/// Keeps a planning failure for the draw that uses this specification, just as a compilation failure is kept.
pub fn Gpu.plan_pipeline(mut g: Gpu, j: PipelineJob) -> Option<PipelinePlan> needs { PipelinePlanning }

/// The only operation a worker performs. It borrows no Gpu, renderer, driver context or mutable cache.
pub fn PipelinePlan.compile(move p: PipelinePlan) -> BuiltPipeline needs { PipelineCompiler }

/// The same protocol in one loading turn, for callers that do not use a worker.
pub fn PipelineJob.make(j: PipelineJob) -> BuiltPipeline needs { PipelinePlanning, PipelineCompiler } fails { Error }

/// Cancels C inputs that were not compiled, on the owner thread.
pub fn PipelinePlan.close(move p: PipelinePlan) needs { PipelinePlanning }

/// Returns a compiled but unpublished handle and all its C inputs on the owner thread.
pub fn BuiltPipeline.close(move b: BuiltPipeline) needs { PipelinePlanning }

/// Publishes on the owner's thread. Old-device and duplicate results are released rather than published.
pub fn Gpu.accept(mut g: Gpu, move b: BuiltPipeline) needs { Driver, PipelinePlanning } fails { Error }
```

## `checked.blood`: Finding mistakes before the driver does, in words that say what to do

```blood
/// Checks every call on its way to the driver below it. `Sim` holds it, and it works over a real GPU
/// too: `provide { platform.Native, gpu.Checked }`.
pub layer Checked: Driver needs { Driver }
```

## `commands.blood`: Recording work for the GPU: uploads, compute passes and render passes

```blood
/// A list of work. Finish it with `submit`.
pub linear struct Commands {
    // private state
}

/// Drawing into one set of targets. Finish it with `end`.
pub linear struct RenderPass {
    // private state
}

/// Running compute shaders. Finish it with `end`.
pub linear struct ComputePass {
    // private state
}

/// A colour texture to draw into.
@derive(Copy)
pub struct ColorTarget {
    pub texture: Texture
    /// Fills the target first. `.None` keeps what is there.
    pub clear: Option<[f32; 4]> = .None
    pub mip: u32 = 0
    /// The slice of an array, cube or volume.
    pub layer: u32 = 0
    /// Where the samples of a multisampled `texture` are averaged into.
    pub resolve: Option<Texture> = .None
    /// The whole texture starts over, so this frame need not wait for the last one to be done with
    /// it. Every other slice and mip becomes undefined.
    pub fresh: bool = false
}

/// A depth texture to test against.
@derive(Copy)
pub struct DepthTarget {
    pub texture: Texture
    /// Fills it first. `.None` keeps what is there.
    pub clear: Option<f32> = .Some(1.0)
    /// Keeps the depth after the pass, for a later pass or a shadow map.
    pub keep: bool = false
    pub layer: u8 = 0
    pub fresh: bool = false
}

/// A texture and how to read it.
@derive(Copy)
pub struct Sampled {
    pub texture: Texture
    pub sampler: Sampler
}

/// A texture a compute pass writes.
@derive(Copy)
pub struct TextureWrite {
    pub texture: Texture
    pub mip: u32 = 0
    pub layer: u32 = 0
}

/// The backend's number for it. Only a backend needs one. It can be reused after submit;
/// a staging owner uses `submission` to tell a still-open list from a submitted one.
pub fn Commands.id(c: Commands) -> u64

/// Hands the work to the GPU and returns at once. Fails with the first thing that went wrong since
/// the commands were started.
pub fn Commands.submit(move c: Commands) needs { Driver } fails { Error }

/// Hands the work to the GPU and waits until it is done.
pub fn Commands.submit_and_wait(move c: Commands, _g: Gpu) needs { Driver } fails { Error }

/// Hands what is recorded so far to the GPU and goes on in a new list, so that long work reaches the card in pieces. Windows
/// resets the driver when one piece keeps the card busy for about two seconds. Between two pieces other programs get their
/// turn.
///
/// ```
/// for piece in rays.tiles(size, budget) {
/// trace(mut c, piece)
/// c.hand_in()
/// }
/// ```
///
/// Call it outside of a pass. Uniforms must be set again after it, and a window's picture is shown and gone. An error
/// comes with `submit`, as always. `Gpu.group_times` tells of the last piece alone.
pub fn Commands.hand_in(mut c: Commands) needs { Driver }

/// Makes `submit` fail with this, unless something went wrong before it. A helper that records work
/// reports through it, so its caller need not check every step.
pub fn Commands.refuse(mut c: Commands, e: Error)

/// The first thing that went wrong so far, in what the backend was not asked about.
pub fn Commands.problem(c: Commands) -> Option<Error>

/// The picture a window shows next, once the display is ready for one. `.None` while the window is
/// minimised. It is gone after `submit`.
pub fn Commands.next_picture(mut c: Commands, s: Surface) -> Option<Texture> needs { Driver }

/// Four floats at a time for `uniform` slots 0 to 3 of the vertex shader. They stay until replaced,
/// across passes.
pub fn Commands.vertex_uniform(mut c: Commands, slot: u32, data: [f32]) needs { Driver }

/// Numbers of the fragment shader. Slot 0 also survives internal shaders used by blits and mips.
pub fn Commands.fragment_uniform(mut c: Commands, slot: u32, data: [f32]) needs { Driver }

/// Compute uniforms are mostly counts, so they are `u32`. Pass a float as `x.to_bits()`, or use
/// `compute_floats`.
pub fn Commands.compute_uniform(mut c: Commands, slot: u32, data: [u32]) needs { Driver }

/// `compute_uniform` for a block of floats, such as the frame's.
pub fn Commands.compute_floats(mut c: Commands, slot: u32, data: [f32]) needs { Driver }

/// Names the work that follows, for a frame debugger such as RenderDoc. Close it with `end_group`.
pub fn Commands.group(mut c: Commands, name: str) needs { Driver }
pub fn Commands.end_group(mut c: Commands) needs { Driver }

/// Fills the smaller mips of a texture from its largest. The texture needs `sampled` and `target`.
pub fn Commands.make_mips(mut c: Commands, t: Texture) needs { Driver }

/// Copies one texture over another and scales it to fit. It converts between formats, so a picture
/// drawn offscreen can go to the window. `from_` needs `sampled`, and `to` needs `target`.
pub fn Commands.blit(mut c: Commands, from_: Texture, to: Texture) needs { Driver }

/// Which bytes `Commands.copy_buffer` reads and where it puts them.
@derive(Copy)
pub struct CopyPlace {
    pub from_at: u32 = 0
    pub to_at: u32 = 0
}

/// Copies part of one buffer to another on the GPU: `c.copy_buffer(a, b, 256, to_at: 1024)`.
pub fn Commands.copy_buffer(mut c: Commands, from_: Buffer, to: Buffer, bytes: u32, at: CopyPlace = CopyPlace {}) needs { Driver }

/// Starts drawing. With no `depth` there is no depth test.
pub fn Commands.render(mut c: Commands, colors: [ColorTarget], depth: Option<DepthTarget> = .None) -> RenderPass needs { Driver }
pub fn RenderPass.end(move p: RenderPass) needs { Driver }

/// Chooses the shaders and state of the draws that follow.
pub fn RenderPass.bind(mut p: RenderPass, x: Pipeline) needs { Driver }

/// Draws into part of the target, in pixels from its top left corner.
pub fn RenderPass.viewport(mut p: RenderPass, x: f32, y: f32, w: f32, h: f32) needs { Driver }

/// Drops every pixel outside a box, in pixels.
pub fn RenderPass.scissor(mut p: RenderPass, x: i32, y: i32, w: i32, h: i32) needs { Driver }

/// The vertex buffers, one per `VertexSlot` of the pipeline. All calls that bind take at most 16.
pub fn RenderPass.vertices(mut p: RenderPass, buffers: [Buffer]) needs { Driver } requires buffers.len() <= 16

/// The index buffer. `wide` indices are `u32`, others `u16`.
pub fn RenderPass.indices(mut p: RenderPass, b: Buffer, wide: bool = false) needs { Driver }

/// Textures with samplers for the vertex shader, from slot 0.
pub fn RenderPass.vertex_textures(mut p: RenderPass, xs: [Sampled]) needs { Driver } requires xs.len() <= 16

/// Storage buffers for the vertex shader, from slot 0.
pub fn RenderPass.vertex_buffers(mut p: RenderPass, xs: [Buffer]) needs { Driver } requires xs.len() <= 16

/// Textures with samplers for the fragment shader, from slot 0.
pub fn RenderPass.textures(mut p: RenderPass, xs: [Sampled]) needs { Driver } requires xs.len() <= 16

/// Storage textures for the fragment shader, from slot 0.
pub fn RenderPass.storage_textures(mut p: RenderPass, xs: [Texture]) needs { Driver } requires xs.len() <= 16

/// Storage buffers for the fragment shader, from slot 0.
pub fn RenderPass.buffers(mut p: RenderPass, xs: [Buffer]) needs { Driver } requires xs.len() <= 16

/// What to draw without an index buffer.
@derive(Copy)
pub struct Draw {
    pub instances: u32 = 1
    pub first_vertex: u32 = 0
    pub first_instance: u32 = 0
}

/// `pass.draw(6, instances: 100)`.
pub fn RenderPass.draw(mut p: RenderPass, vertices: u32, how: Draw = Draw {}) needs { Driver }

/// What to draw through the index buffer.
@derive(Copy)
pub struct DrawIndexed {
    pub instances: u32 = 1
    pub first_index: u32 = 0
    /// Added to every index.
    pub base_vertex: i32 = 0
    pub first_instance: u32 = 0
}

pub fn RenderPass.draw_indexed(mut p: RenderPass, indices: u32, how: DrawIndexed = DrawIndexed {}) needs { Driver }

/// Runs `count` draws whose arguments the GPU reads from `args`: four `u32`s each, in the order
/// vertices, instances, first vertex, first instance.
pub fn RenderPass.draw_indirect(mut p: RenderPass, args: Buffer, count: u32, offset: u32 = 0) needs { Driver }

/// Like `draw_indirect` with five words each: indices, instances, first index, base vertex, first
/// instance.
pub fn RenderPass.draw_indexed_indirect(mut p: RenderPass, args: Buffer, count: u32, offset: u32 = 0) needs { Driver }

/// Starts a compute pass that may write these textures and buffers and no others. Writes of one
/// dispatch are not visible to the next in the same pass, so start a new pass between them.
pub fn Commands.compute(mut c: Commands, textures: [TextureWrite], buffers: [Buffer]) -> ComputePass needs { Driver }
pub fn ComputePass.end(move p: ComputePass) needs { Driver }
pub fn ComputePass.bind(mut p: ComputePass, x: ComputePipeline) needs { Driver }

/// Textures with samplers, from slot 0.
pub fn ComputePass.textures(mut p: ComputePass, xs: [Sampled]) needs { Driver } requires xs.len() <= 16

/// Read-only storage textures, from slot 0.
pub fn ComputePass.storage_textures(mut p: ComputePass, xs: [Texture]) needs { Driver } requires xs.len() <= 16

/// Read-only storage buffers, from slot 0.
pub fn ComputePass.buffers(mut p: ComputePass, xs: [Buffer]) needs { Driver } requires xs.len() <= 16

/// Runs `x * y * z` workgroups. An empty dimension sends no work to the driver.
pub fn ComputePass.dispatch(mut p: ComputePass, x: u32, y: u32 = 1, z: u32 = 1) needs { Driver }

/// Runs as many workgroups as the three `u32`s at `offset` in `args` say.
pub fn ComputePass.dispatch_indirect(mut p: ComputePass, args: Buffer, offset: u32 = 0) needs { Driver }
```

## `device.blood`: The GPU: the resources it owns, and the ways data gets out of it

```blood
/// An open GPU. It owns every buffer, texture, sampler and pipeline made through it, and `close`
/// releases what is left. A backend opens it: `platform.open_gpu(p)?`, or `gpu.simulated()` in a test.
pub linear struct Gpu {
    // private state
}

/// Memory on the GPU.
@derive(Copy, Eq)
pub struct Buffer {
    pub bytes: u32
    // private state
}

/// A texture on the GPU.
@derive(Copy, Eq)
pub struct Texture {
    pub width: u32
    pub height: u32
    pub format: Format
    pub layers: u32
    pub mips: u32
    pub shape: Shape
    // private state
}

@derive(Copy, Eq)
pub struct Sampler {
    // private state
}

/// Shaders and fixed state for drawing.
@derive(Copy, Eq)
pub struct Pipeline {
    // private state
}

/// A compute shader, ready to dispatch.
@derive(Copy, Eq)
pub struct ComputePipeline {
    pub threads: [u32; 3]
    // private state
}

/// Where a window shows its pictures. A backend makes it: `platform.attach(g, window)?`.
@derive(Copy, Eq)
pub struct Surface {
    pub format: Format
    // private state
}

/// The backend's number for it. Only a backend needs one. A pass that keeps something on the card between
/// frames compares `Gpu.id`: two GPUs that were open in one program never have the same one.
pub fn Buffer.id(b: Buffer) -> u64
pub fn Texture.id(t: Texture) -> u64
pub fn Sampler.id(s: Sampler) -> u64
pub fn Pipeline.id(p: Pipeline) -> u64
pub fn ComputePipeline.id(p: ComputePipeline) -> u64
pub fn Gpu.id(g: Gpu) -> u64

/// For a backend that has opened a device: the `Gpu` that passes use.
pub fn Gpu.adopt(device: u64) -> Gpu

/// Stands where a GPU was closed and the next one is not open yet. It can only be closed.
pub fn Gpu.none() -> Gpu

/// For a backend that has a window: its pictures as the contract knows them.
pub fn Surface.adopt(id: u64, format: Format) -> Surface

/// Waits for the GPU to finish, releases everything it owns and closes it.
pub fn Gpu.close(move g: Gpu) needs { Driver }

/// What the card and its backend can do.
pub fn Gpu.caps(g: Gpu) -> Caps needs { Driver }

/// Whether the card stopped answering, for example because a shader ran for too long and the system started the
/// driver again. Everything on it is gone, and it never comes back: close this GPU, open another one and load again.
/// `platform.play` does all of that for a game.
///
/// Until then every call that can fail says `gpu.LOST`, and the others do nothing. So a frame is recorded as usual,
/// and only whoever submits has to ask.
pub fn Gpu.lost(g: Gpu) -> bool needs { Driver }

/// Turns the card's clock on: from now on it times every group of commands (`Commands.group`). The renderer makes a group
/// of each pass, so a frame then tells how long each pass took. Only a card with `caps().timestamps` can.
///
/// ```
/// g.time_groups(true)
/// // In every frame, after `submit`:
/// for x in g.group_times() { show(x.name, x.ms) }     // a frame or two late, and empty when nothing is new
/// ```
pub fn Gpu.time_groups(g: Gpu, on: bool) needs { Driver }

/// The times of the newest list that is done and has groups. It never waits, and tells each list once.
///
/// The card may work on several passes at once. A group then ends when all of its work is done, so the times of
/// passes that overlap add up to more than the whole.
pub fn Gpu.group_times(g: Gpu) -> Vec<GroupTime> needs { Driver }

/// Whether the card can use `format` in all the ways `uses` names at once.
pub fn Gpu.supports(g: Gpu, format: Format, uses: TextureUse) -> bool needs { Driver }

/// Whether the card can draw into `format` with so many samples a pixel. Every card has 1 and 4, and most have 2 and 8.
pub fn Gpu.takes_samples(g: Gpu, format: Format, samples: u32) -> bool needs { Driver }

/// Nanoseconds on a clock that never goes back, to measure with.
pub fn Gpu.now_ns(_g: Gpu) -> u64 needs { Driver }

/// Waits until the GPU has nothing left to do. Returns at once when `caps().waits` is false.
pub fn Gpu.wait(g: Gpu) needs { Driver }

/// Makes a buffer: `g.buffer(4096, vertex: true)`. Its contents start undefined.
pub fn Gpu.buffer(mut g: Gpu, bytes: u32, uses: BufferUse) -> Buffer needs { Driver } fails { Error }

/// Makes a texture. Its contents start undefined.
pub fn Gpu.texture(mut g: Gpu, spec: TextureSpec) -> Texture needs { Driver } fails { Error }
pub fn Gpu.sampler(mut g: Gpu, spec: SamplerSpec = SamplerSpec {}) -> Sampler needs { Driver } fails { Error }

/// Shares a pipeline for this complete specification on this device. The last release gives it back.
/// Preparation and drawing use this same cache; different shader bytes, formats or fixed state never share.
pub fn Gpu.pipeline(mut g: Gpu, spec: GraphicsSpec) -> Pipeline needs { Driver } fails { Error }

/// Builds a pipeline for a compute shader.
pub fn Gpu.compute(mut g: Gpu, shader: Shader) -> ComputePipeline needs { Driver } fails { Error }

/// Names a buffer or a texture for error messages and for a frame debugger such as RenderDoc.
pub fn Gpu.name_buffer(g: Gpu, x: Buffer, name: str) needs { Driver }
pub fn Gpu.name_texture(g: Gpu, x: Texture, name: str) needs { Driver }

/// Frees a buffer once the GPU is done with it.
pub fn Gpu.release_buffer(mut g: Gpu, x: Buffer) needs { Driver }

/// Frees a compute pipeline once submitted work no longer needs it.
pub fn Gpu.release_compute(mut g: Gpu, x: ComputePipeline) needs { Driver }

/// Frees a texture once the GPU is done with it.
pub fn Gpu.release_texture(mut g: Gpu, x: Texture) needs { Driver }

/// Frees a sampler once the GPU is done with it.
pub fn Gpu.release_sampler(mut g: Gpu, x: Sampler) needs { Driver }

/// Frees a drawing pipeline once the GPU is done with it.
pub fn Gpu.release_pipeline(mut g: Gpu, x: Pipeline) needs { Driver }

/// A matrix as the 16 floats a shader's `float4x4` uniform reads.
pub fn matrix(m: math.Mat4) -> [f32; 16]

/// Reads one mip of one slice back as rows from top to bottom with no gaps. It waits for the GPU, so
/// it is for tests, screenshots and tools.
pub fn Gpu.read_texture(g: Gpu, t: Texture, layer: u32 = 0) -> Vec<u8> needs { Driver } fails { Error }

/// `read_texture` for a smaller mip.
pub fn Gpu.read_mip(g: Gpu, t: Texture, mip: u32, layer: u32 = 0) -> Vec<u8> needs { Driver } fails { Error }

/// Reads `bytes` of a buffer back. It waits for the GPU.
pub fn Gpu.read_buffer(g: Gpu, b: Buffer, offset: u32, bytes: u32) -> Vec<u8> needs { Driver } fails { Error }

/// `read_buffer` as `u32`s.
pub fn Gpu.read_u32(g: Gpu, b: Buffer, first: u32, count: u32) -> Vec<u32> needs { Driver } fails { Error }

/// `read_buffer` as `f32`s.
pub fn Gpu.read_f32(g: Gpu, b: Buffer, first: u32, count: u32) -> Vec<f32> needs { Driver } fails { Error }

/// Bytes on their way back from the GPU. Finish it with `take`.
///
/// ```
/// let d = g.download(counters, 0, 16)?     // returns at once
/// // In later frames:
/// if d.ready(g) { let bytes = d.take(g)? }
/// ```
///
/// When the graphics card was lost meanwhile, `take` with the next `g` fails and changes nothing there.
pub linear struct Download {
    pub bytes: u32
    // private state
}

/// Starts to read `bytes` of a buffer as the work submitted so far leaves it, and returns at once. A
/// frame that wants to know what the last ones counted uses it, because `read_buffer` waits.
pub fn Gpu.download(g: Gpu, b: Buffer, offset: u32, bytes: u32) -> Download needs { Driver } fails { Error }

/// Whether `take` would return without waiting.
pub fn Download.ready(d: Download, g: Gpu) -> bool needs { Driver }

/// The bytes. It waits for the GPU when they are not `ready`.
pub fn Download.take(move d: Download, g: Gpu) -> Vec<u8> needs { Driver } fails { Error }

/// Starts a list of work.
pub fn Gpu.commands(g: Gpu) -> Commands needs { Driver } fails { Error }
```

## `driver.blood`: What a backend implements

```blood
/// A GPU call that failed: what was tried, and why it did not work.
@derive(Eq, Show)
pub struct Error {
    pub what: str
    pub why: str
}

/// The whole message: `could not open the window: ..`.
pub fn Error.text(e: Error) -> str

/// Why every call fails once the card is lost.
pub const LOST: str = "the graphics card stopped answering, and everything on it is gone. Close this GPU, open it again and load again"

/// The bits of a number that say which GPU it is of: a device has them, and so has everything that was made on it, its
/// lists and its passes. A backend gives each device that it opens other ones. The rest of a number may come again, such
/// as an address, so these bits are what keeps a thing of a closed GPU apart from the things of the next one.
pub const OWNER: u64 = 0xFFFF_0000_0000_0000

/// Whether two numbers are of the same GPU.
pub fn same_gpu(a: u64, b: u64) -> bool

/// Why something that a pass kept can not be used with the GPU that is open now.
pub const CLOSED: str = "it was made on a GPU that was closed since, for example because the card was lost. Compare `g.id()` with the number you saw last, and make it again when that is another one, as `engine/screen` does"

/// What a card and its backend can do. The first group holds for every backend. The second lists what
/// only some offer, so a pass asks before it takes a faster path, and always has one that asks nothing.
pub struct Caps {
    /// `direct3d12`, `vulkan` or `sim`.
    pub driver: str
    /// The name of the graphics card.
    pub card: str
    /// The most of each that one shader stage may use.
    pub samplers: u32 = 16
    pub storage_textures: u32 = 8
    pub storage_buffers: u32 = 8
    pub uniforms: u32 = 4
    pub color_targets: u32 = 8
    /// The budget for colour attachments of one pass. Native backends allow eight 16-byte targets.
    pub color_bytes_per_sample: u32 = 128
    /// Whether a call may wait for the GPU. Browser main threads cannot; use readback tickets there.
    pub waits: bool = true
    /// Pipeline jobs may compile on a worker while the same device draws. The device must stay open until the worker joins.
    pub background_pipelines: bool = false

    /// Times groups of commands by the card's own clock: `Gpu.time_groups`. SDL 3.4.22 cannot.
    pub timestamps: bool = false
    /// Takes the number of draws from a buffer.
    pub draw_count: bool = false
    /// Indexes one large table of textures in a shader.
    pub bindless: bool = false
    pub atomics64: bool = false
    pub subgroups: bool = false
    pub mesh_shaders: bool = false
    /// Answers rays itself: `Gpu.ray_shape` and `Gpu.ray_scene`. `engine/rays` has trees for every card.
    pub rays: bool = false
    /// Runs compute beside drawing on a queue of its own.
    pub async_compute: bool = false
}

/// How long the card worked on one group of commands, by the card's own clock.
@derive(Eq, Show)
pub struct GroupTime {
    /// The name that `Commands.group` got. The first of a list is `(all)`, the whole list.
    pub name: str
    /// How many groups are around it. 0 for `(all)`.
    pub depth: u32
    pub ms: f32
}

/// The things a GPU owns.
@derive(Copy, Eq, Show)
pub enum Kind { Buffer, Texture, Sampler, Pipeline, Compute, Staging, RayShape }

/// One copy from staging memory to a buffer.
@derive(Copy)
pub struct BufferCopy {
    pub from_: u32
    pub to: Buffer
    pub offset: u32
    pub bytes: u32
}

/// One copy from staging memory to rows of a mip of a texture.
@derive(Copy)
pub struct TextureCopy {
    pub from_: u32
    pub to: Texture
    pub mip: u32
    pub layer: u32
    /// The first row, and how many.
    pub top: u32
    pub rows: u32
}

/// A copy on its way from the GPU: the memory it goes to, and the fence that says when it is there.
@derive(Copy)
pub struct Reading {
    pub memory: u64
    pub fence: u64
}

/// A picture that a window lends for one command list.
@derive(Copy)
pub struct Lent {
    pub texture: u64
    pub width: u32
    pub height: u32
}

/// Everything a backend supplies. Ids are the backend's own numbers, and 0 means none. A call on pass
/// 0 does nothing, because its pass never started. Recording never fails: `submit` reports the first
/// thing that went wrong.
pub service Driver {
    fn caps(device: u64) -> Caps;
    fn supports(device: u64, format: Format, uses: TextureUse) -> bool;
    /// Whether a target of this format can have so many samples a pixel.
    fn takes_samples(device: u64, format: Format, samples: u32) -> bool;
    /// Nanoseconds on a clock that never goes back.
    fn now_ns() -> u64;
    /// Waits on a device with `Caps.waits`; otherwise returns at once.
    fn wait(device: u64);
    /// Closes the device. `Gpu.close` has dropped everything it owned.
    fn close(device: u64);
    /// Whether the card stopped answering. It never comes back. From then on calls that can fail say `LOST`, and
    /// the others do nothing, but for `drop` and `close`, which still give back what the device holds.
    fn lost(device: u64) -> bool;

    fn make_buffer(device: u64, bytes: u32, uses: BufferUse) -> u64 fails { Error };
    fn make_texture(device: u64, spec: TextureSpec) -> u64 fails { Error };
    fn make_sampler(device: u64, spec: SamplerSpec) -> u64 fails { Error };
    fn make_pipeline(device: u64, spec: GraphicsSpec) -> u64 fails { Error };
    fn make_compute(device: u64, shader: Shader) -> u64 fails { Error };
    /// Registers a pipeline compiled from a plan, for validation on the owner thread.
    fn adopt_pipeline(device: u64, id: u64, code: PipelineCode);
    /// Publishes an already-compiled plan on its owner thread. Ordinary backends make it there instead.
    fn finish_pipeline(device: u64, code: PipelineCode, _words: [u64], _answer: CompiledPipeline, discard: bool) -> u64 fails { Error } {
        if discard { return 0 }
        match code { .Drawing(spec) => Driver.make_pipeline(device, spec)?, .Computing(shader) => Driver.make_compute(device, shader)? }
    }
    fn make_staging(device: u64, bytes: u32) -> u64 fails { Error };
    /// These two fail where `Caps.rays` is false. A ray scene is a buffer, also for `drop`.
    fn make_ray_shape(device: u64, spec: RayShapeSpec) -> u64 fails { Error };
    fn make_ray_scene(device: u64, most: u32) -> u64 fails { Error };
    /// Names a buffer or a texture for error messages and frame debuggers.
    fn label(device: u64, kind: Kind, id: u64, name: str);
    /// Frees it once the GPU is done with it.
    fn drop(device: u64, kind: Kind, id: u64);

    /// Opens staging memory for writing and gives its address. `put_*` writes at an address past it.
    fn map(device: u64, staging: u64) -> u64 fails { Error };
    fn put_bytes(at: u64, data: [u8]);
    fn put_f32(at: u64, data: [f32]);
    fn put_u32(at: u64, data: [u32]);
    fn unmap(device: u64, staging: u64);

    fn read_buffer(device: u64, b: Buffer, offset: u32, bytes: u32) -> Vec<u8> fails { Error };
    fn read_texture(device: u64, t: Texture, mip: u32, layer: u32) -> Vec<u8> fails { Error };

    /// Starts to copy bytes of a buffer to memory the CPU can read, and gives a number for the copy.
    fn start_read(device: u64, b: Buffer, offset: u32, bytes: u32) -> Reading fails { Error };
    fn is_read(device: u64, r: Reading) -> bool;
    /// Waits for the copy if it must, hands over the bytes and frees what the copy took.
    fn finish_read(device: u64, r: Reading, bytes: u32) -> Vec<u8> fails { Error };

    fn begin(device: u64) -> u64 fails { Error };
    fn submit(device: u64, c: u64, wait: bool) fails { Error };
    /// The picture `surface` shows next. `.None` while its window is minimised.
    fn lend_picture(c: u64, surface: u64) -> Option<Lent> fails { Error };
    fn copy_in(c: u64, staging: u64, buffers: [BufferCopy], textures: [TextureCopy]);
    fn copy_buffer(c: u64, from_: Buffer, from_at: u32, to: Buffer, to_at: u32, bytes: u32);
    /// `bend` fits a shape that was built before to its moved corners. A backend checks for itself whatever could lose
    /// the card: that the corners are inside their buffer, that a scene holds only shapes that are built, and that a
    /// shader asks no scene whose shapes changed or went since.
    fn build_rays(c: u64, x: RayShape, corners: Buffer, first: u32, bend: bool);
    fn place_rays(c: u64, scene: Buffer, things: [RayThing]);
    fn make_mips(c: u64, t: Texture);
    fn blit(c: u64, from_: Texture, to: Texture);
    fn uniform_f32(c: u64, stage: Stage, slot: u32, data: [f32]);
    fn uniform_u32(c: u64, stage: Stage, slot: u32, data: [u32]);
    /// Turns the timing of groups on or off, for the lists that begin from now on. Without `Caps.timestamps` it does
    /// nothing.
    fn time_groups(device: u64, on: bool);
    /// The times of the newest list with groups that is done and was not told yet. Empty when there is none.
    fn group_times(device: u64) -> Vec<GroupTime>;
    fn group(c: u64, name: str);
    fn end_group(c: u64);

    fn begin_render(c: u64, colors: [ColorTarget], depth: Option<DepthTarget>) -> u64;
    fn bind(p: u64, x: Pipeline);
    fn viewport(p: u64, x: f32, y: f32, w: f32, h: f32);
    fn scissor(p: u64, x: i32, y: i32, w: i32, h: i32);
    fn bind_vertices(p: u64, xs: [Buffer]);
    fn bind_indices(p: u64, b: Buffer, wide: bool);
    fn bind_textures(p: u64, stage: Stage, xs: [Sampled]);
    fn bind_storage_textures(p: u64, stage: Stage, xs: [Texture]);
    fn bind_buffers(p: u64, stage: Stage, xs: [Buffer]);
    fn draw(p: u64, vertices: u32, how: Draw);
    fn draw_indexed(p: u64, indices: u32, how: DrawIndexed);
    fn draw_indirect(p: u64, args: Buffer, indexed: bool, count: u32, offset: u32);
    fn end_render(p: u64);

    fn begin_compute(c: u64, textures: [TextureWrite], buffers: [Buffer]) -> u64;
    fn bind_compute(p: u64, x: ComputePipeline);
    fn dispatch(p: u64, x: u32, y: u32, z: u32);
    fn dispatch_indirect(p: u64, args: Buffer, offset: u32);
    fn end_compute(p: u64);
}
```

## `losing.blood`: Pretending that the card is lost, to test what comes after

```blood
/// When a device is lost: right after `submits` lists of work went out and `calls` more calls were made. So `calls`
/// puts the loss into the middle of a frame.
@derive(Copy)
pub struct Loss {
    pub submits: u64
    pub calls: u64 = 0
    /// Only the words of a failed call tell of it, and `lost` goes on saying no. SDL's Vulkan backend can be so.
    pub quiet: bool = false
}

/// What `Losing` saw.
pub service Losses {
    /// How many devices were lost so far.
    fn count() -> u64;
    /// Calls on a lost device that may crash a driver, one line each. A backend that takes care makes none.
    fn problems() -> Vec<str>;
}

/// Lets the first device go after `plan[0]`, the second after `plan[1]`, and so on. Later ones stay.
///
/// ```
/// provide { platform.Native, gpu.Losing([gpu.Loss { submits: 300 }]), platform.Desktop(options) } { sack.run<MyGame>()? }
/// ```
///
/// The game goes on, and a test looks at what is left of it. The devices below are fine, and whoever closes a lost
/// one closes the real one with it.
///
/// It is as rough as a real driver: a call that cannot fail is swallowed without a word, `is_read` stays false for
/// ever, and uniform data, mips and blits for a lost device are a problem even when nobody was told, because SDL 3.4.22 crashes there.
pub layer Losing(plan: Vec<Loss>): Driver, Losses needs { Driver }
```

## `memory.blood`: A GPU that draws nothing

```blood
/// The simulator: a GPU in memory, with every call checked. A test writes `provide { gpu.Sim }`.
pub bundle Sim = { Memory, Checked, ImmediatePlans, ImmediateCompiler }

/// Pipeline creation calls seen by the simulator, for tests that forbid compilation during play.
pub service SimCounts { fn pipelines() -> [u64; 2]; }

/// A new device of the simulator. Its number comes from the simulator's own clock, which counts calls and nothing else.
pub fn simulated() -> Gpu needs { Driver }

/// The same with `caps().rays`, for tests of a layer that builds ray shapes. No ray is answered, as no shader runs.
pub fn simulated_with_rays() -> Gpu needs { Driver }

/// The number of a weak card in the simulator: `gpu.Gpu.adopt(gpu.WEAK_CARD)`. It has 1 GB for textures, and draws
/// edges with 2 or 4 samples and not with 8. As with SDL, a dropped texture keeps its memory until work is submitted or
/// waited for.
pub const WEAK_CARD: u64 = 0xEAC

/// Where the simulator's window shows its pictures.
pub fn simulated_surface(format: Format = Format.Bgra8Srgb) -> Surface

/// `Driver` in memory. Shaders do not run: a texture reads back as zeros, and a buffer as what was
/// uploaded or copied to it. The clock moves a microsecond each time it is read. A download is ready once
/// another list of work was submitted, so a test can see it on its way. Use it through `Sim`.
pub layer Memory: Driver, SimCounts
```

## `rays.blood`: Rays that the card itself answers

```blood
/// The most triangles of one ray shape, solid and asked together.
pub const MOST_RAY_TRIANGLES: u32 = 1 << 24

/// The most things of one ray scene. `RayThing.number` is below it. Vulkan promises no more on any card.
pub const MOST_RAY_THINGS: u32 = (1 << 24) - 1

/// Why a ray shape or scene cannot be made.
pub const NO_RAYS: str = "this GPU answers no rays itself. Ask `g.caps().rays` first. `engine/rays` has trees in compute shaders, which every card can walk"

/// Bytes of one triangle in a buffer of corners.
pub const RAY_TRIANGLE: u32 = 48

/// How many triangles a ray shape has room for.
@derive(Copy)
pub struct RayShapeSpec {
    /// Triangles that stop every ray.
    pub solid: u32 = 0
    /// Triangles behind them that a shader is asked about.
    pub asks: u32 = 0
    /// Its corners move, so `bend_rays` may follow `build_rays`. A shape that does not bend is quicker to ask.
    pub bends: bool = false
}

/// The triangles of one model. `Gpu.close` releases it.
@derive(Copy, Eq)
pub struct RayShape {
    pub solid: u32
    pub asks: u32
    pub bends: bool
    // private state
}

/// One thing in a ray scene.
@derive(Copy)
pub struct RayThing {
    pub shape: RayShape
    /// From the shape's own space to the world: three rows of four, as in `x' = rows[0..4] . (x, y, z, 1)`.
    pub rows: [f32; 12]
    /// What the shader gets back for a hit.
    pub number: u32
    /// A ray meets the thing when it shares a bit with the mask of the ray. Only the low 8 bits count. 0 hides it.
    pub meets: u32 = 0xFF
}

/// Whether a ray can hit the thing: its mask is not 0, its shape has triangles, and its `rows` can be turned round. A card
/// needs the last for every thing. A side of less than a billionth of a millimetre counts as none.
pub fn RayThing.is_there(x: RayThing) -> bool

/// Makes room for a ray shape. It fails where `caps().rays` is false.
pub fn Gpu.ray_shape(mut g: Gpu, spec: RayShapeSpec) -> RayShape needs { Driver } fails { Error }

/// Makes a ray scene with room for `most` things. It is a buffer that only `place_rays` fills and only a shader for the
/// card's rays reads.
pub fn Gpu.ray_scene(mut g: Gpu, most: u32) -> Buffer needs { Driver } fails { Error }

/// Frees a ray shape once the GPU is done with it. A scene that still has it is out of date.
pub fn Gpu.release_ray_shape(mut g: Gpu, x: RayShape) needs { Driver }

/// The number of a ray shape for a backend.
pub fn RayShape.id(x: RayShape) -> u64

/// All its triangles.
pub fn RayShape.triangles(x: RayShape) -> u32

/// Builds a ray shape from its triangles in `corners`, of which the first is triangle `first`. The solid ones come first.
/// Call it outside of a pass, after what writes the corners. It can be built again with other corners at any time.
pub fn Commands.build_rays(mut c: Commands, x: RayShape, corners: Buffer, first: u32) needs { Driver }

/// Fits a ray shape to corners that have moved. It is much quicker than to build it again. After many of them, or when
/// triangles went far from where they were, rays get slower, and `build_rays` helps.
pub fn Commands.bend_rays(mut c: Commands, x: RayShape, corners: Buffer, first: u32) needs { Driver }

/// Says what stands in a ray scene, in the place of what stood there before. Call it outside of a pass, after the shapes
/// are built and before the pass that casts rays.
pub fn Commands.place_rays(mut c: Commands, scene: Buffer, things: [RayThing]) needs { Driver }
```

## `readback.blood`: Reading from the GPU in every frame, a few frames late and without waiting

```blood
/// Holds at most one download, from the frame that asks to the frame that gets the answer. The compiler
/// wants a `Download` finished by the function that holds it. This one can be a field of a renderer.
///
/// ```
/// let counts = gpu.Readback.new()
/// // In every frame:
/// if counts.take(g)? is .Some(words) { show(words) }
/// counts.ask(g, counters, 0, 4)?     // does nothing while an answer is on its way
/// // At the end:
/// counts.close(g)
/// ```
pub struct Readback {
    // private state
}

pub fn Readback.new() -> Readback

/// Starts to read `count` words of 32 bits from word `first`, as the work submitted so far leaves them.
/// It returns at once. While an earlier answer has not been taken it does nothing.
pub fn Readback.ask(mut r: Readback, g: Gpu, b: Buffer, first: u32, count: u32) needs { Driver } fails { Error }

/// The words, once they have arrived. `.None` while they are on their way, and when nobody asked.
pub fn Readback.take(mut r: Readback, g: Gpu) -> Option<Vec<u32>> needs { Driver } fails { Error }

/// The words of the last `ask`, and waits for them when they are not there yet. For a run that has to give the same result on
/// every computer: it asks in some frames and takes the answer a fixed number of frames later. `.None` when nobody asked.
pub fn Readback.wait(mut r: Readback, g: Gpu) -> Option<Vec<u32>> needs { Driver } fails { Error }

/// Frees what a running download took. It waits for the GPU when there is one.
pub fn Readback.close(move r: Readback, g: Gpu) needs { Driver }
```

## `shaders.blood`: `shaders`

```blood
/// `depth_fs` of `shaders/depth.slang`.
pub fn depth_fs() -> gpu.Shader
```

## `staging.blood`: Moving data to the GPU

```blood
/// Collects the uploads of one frame in memory the GPU can read, then copies them in one go.
///
/// ```
/// staging.f32s(g, instances, 0, numbers)
/// staging.image(g, texture, pixels)
/// staging.flush(g, mut commands)
/// ```
///
/// An upload that does not fit is not made. `flush` passes the error on, and `submit` reports it.
pub struct Staging {
    pub bytes: u64
    // private state
}

/// Makes room for `bytes` of uploads per frame. Release it with `Gpu.release_staging`.
pub fn Gpu.staging(g: Gpu, bytes: u32) -> Staging needs { Driver } fails { Error }
pub fn Gpu.release_staging(g: Gpu, move s: Staging) needs { Driver }

/// Bytes that still fit before the next `flush`, not counting the gaps between uploads.
pub fn Staging.free(s: Staging) -> u64

/// Queues bytes for a buffer, `offset` bytes from its start.
pub fn Staging.bytes(mut s: Staging, g: Gpu, to: Buffer, offset: u32, data: [u8]) needs { Driver }

/// Queues floats for a buffer, `offset` bytes from its start.
pub fn Staging.f32s(mut s: Staging, g: Gpu, to: Buffer, offset: u32, data: [f32]) needs { Driver }

/// Queues `u32`s for a buffer, `offset` bytes from its start.
pub fn Staging.u32s(mut s: Staging, g: Gpu, to: Buffer, offset: u32, data: [u32]) needs { Driver }

/// Which part of a texture an image fills.
@derive(Copy)
pub struct Slice {
    pub mip: u32 = 0
    /// The slice of an array, cube or volume.
    pub layer: u32 = 0
}

/// Queues a whole mip of a texture: rows from top to bottom with no gaps.
pub fn Staging.image(mut s: Staging, g: Gpu, to: Texture, pixels: [u8], where_: Slice = Slice {}) needs { Driver }

/// Queues some rows of a texture's largest mip, from row `top` on, so a large image can arrive over
/// several frames.
pub fn Staging.rows(mut s: Staging, g: Gpu, to: Texture, top: u32, pixels: [u8]) needs { Driver }

/// Bytes in one mip of one slice.
pub fn mip_bytes(t: Texture, mip: u32) -> u64

/// Records the copies. Draws and dispatches recorded later see the new data. Afterwards the staging
/// memory is empty again, also when the GPU still reads the last frame's.
pub fn Staging.flush(mut s: Staging, g: Gpu, mut c: Commands) needs { Driver }
```

## `submission.blood`: A lazy CPU receipt for work handed to the driver

```blood
/// A command submission receipt. Close it once after use, as with Readback.
/// Its number belongs to this receipt, independently of reusable backend command handles.
pub struct Submission {
    // private state
}

/// Obtains a receipt for this list. It becomes sent after submit, submit_and_wait or hand_in hands this list to the driver.
/// This allocates only when requested. A new list after hand_in has a separate receipt.
pub fn Commands.submission(mut c: Commands) -> Submission fails { Error }

/// Whether this list has actually been submitted. False for a still-open or closed receipt, or when the driver refused the list.
pub fn Submission.sent(s: Submission) -> bool

/// Releases this receipt's CPU state. Other receipts for the same submission remain independent.
pub fn Submission.close(move s: Submission)
```

## `summed.blood`: One number for all that a program sends to the card, to prove that a change of the code changes nothing

```blood
/// What went to the driver so far.
@derive(Copy, Eq, Show)
pub struct Sum {
    pub calls: u64 = 0
    /// What was written into staging memory and into uniforms.
    pub bytes: u64 = 0
    /// Of the name of each call and everything that it was given, in order.
    pub hash: u64 = 0xcbf29ce484222325
}

/// What `Summed` counted.
pub service Sums {
    fn taken() -> Sum;
}

/// Adds up every call on its way to the driver below. Name it after `gpu.Sim`.
pub layer Summed: Driver, Sums needs { Driver }
```

## `types.blood`: What resources and pipelines are made of

```blood
/// The most pixels a texture may be wide or high.
pub const LARGEST_SIDE: u32 = 16384

/// The layout of one texel. `Srgb` formats convert to and from linear light on their own.
@derive(Copy, Eq, Show)
pub enum Format {
    R8, Rg8, Rgba8, Rgba8Srgb, Bgra8, Bgra8Srgb, Rgb10a2,
    R16Float, Rg16Float, Rgba16Float, R32Float, Rg32Float, Rgba32Float, Rg11b10Float,
    R32Uint, Rg32Uint,
    Bc1Srgb, Bc3Srgb, Bc4, Bc5, Bc6hFloat, Bc7, Bc7Srgb,
    Depth16, Depth32, Depth24Stencil8, Depth32Stencil8,
}

/// Bytes in one texel, or in one 4 by 4 block of a `Bc` format.
pub fn Format.bytes(f: Format) -> u32

/// Texels along one side of a block: 4 for the `Bc` formats, else 1.
pub fn Format.block(f: Format) -> u32

/// Whether it holds depth, so a pass tests against it instead of drawing colour into it.
pub fn Format.is_depth(f: Format) -> bool

/// What a buffer is for. Name every use: `gpu.buffer(4096, vertex: true, compute_write: true)`.
@derive(Copy)
pub struct BufferUse {
    pub vertex: bool = false
    pub index: bool = false
    /// Holds draw or dispatch arguments.
    pub indirect: bool = false
    /// Read by vertex or fragment shaders as a `StructuredBuffer`.
    pub storage: bool = false
    pub compute_read: bool = false
    pub compute_write: bool = false
    /// Holds triangles for `Commands.build_rays`.
    pub ray_corners: bool = false
}

/// What a texture is for.
@derive(Copy)
pub struct TextureUse {
    /// Read through a sampler.
    pub sampled: bool = false
    /// Drawn into as colour or as depth, whichever its format is.
    pub target: bool = false
    /// Read by vertex or fragment shaders without a sampler.
    pub storage: bool = false
    pub compute_read: bool = false
    pub compute_write: bool = false
    /// Read and written by the same compute shader. Few formats allow it: ask `Gpu.supports`.
    pub compute_read_write: bool = false
}

/// How a texture's slices relate.
@derive(Copy, Eq, Show)
pub enum Shape { Flat, Array, Volume, Cube }

/// A texture to create.
@derive(Copy)
pub struct TextureSpec {
    pub width: u32
    pub height: u32
    pub format: Format = Format.Rgba8Srgb
    pub uses: TextureUse = TextureUse { sampled: true }
    pub shape: Shape = Shape.Flat
    /// Slices of an array, depth of a volume, 6 for a cube.
    pub layers: u32 = 1
    pub mips: u32 = 1
    /// 1, 2, 4 or 8 samples per pixel. More than 1 needs a resolve target to be read.
    pub samples: u32 = 1
}

/// How a shader reads between and beyond texels.
@derive(Copy)
pub struct SamplerSpec {
    pub smooth: bool = true
    /// Repeats outside 0 to 1 instead of holding the edge.
    pub repeat: bool = false
    /// 1 turns anisotropic filtering off.
    pub anisotropy: f32 = 1.0
    /// Compares with a depth value instead of returning it. Shadow maps use it.
    pub compare: Option<Compare> = .None
}

/// A depth or shadow test. It passes when the new value is `Less` than the stored one, and so on.
@derive(Copy, Eq, Show)
pub enum Compare { Never, Less, Equal, LessEqual, Greater, NotEqual, GreaterEqual, Always }

/// One vertex input. Its offset and location follow from its place in the list.
@derive(Copy, Eq, Show)
pub enum Attribute { F32, F32x2, F32x3, F32x4, U32, U32x2, U32x4, U8x4, Unorm8x4, Snorm16x2, Snorm16x4, F16x2, F16x4 }

/// Bytes the attribute takes in a vertex.
pub fn Attribute.bytes(a: Attribute) -> u32

/// One vertex buffer: its attributes in order, packed with no gaps.
@derive(Eq)
pub struct VertexSlot {
    pub attributes: Vec<Attribute>
    /// Steps once per instance instead of once per vertex.
    pub per_instance: bool = false
}

/// Bytes from one vertex to the next.
pub fn VertexSlot.pitch(s: VertexSlot) -> u32

/// How a colour mixes with what is there.
@derive(Copy, Eq, Show)
pub enum Blend {
    /// Replaces it.
    Opaque
    /// Covers it by the colour's alpha.
    Alpha
    /// Covers it, for colours already multiplied by their alpha.
    Premultiplied
    /// Adds light to it.
    Add
    /// Scales what is there by the colour. Shade and vignettes use it.
    Multiply
    /// Makes it brighter and never more than white, for colours already multiplied by their alpha.
    Screen
}

/// One colour output of a pipeline.
@derive(Copy, Eq)
pub struct Output {
    pub format: Format
    pub blend: Blend = Blend.Opaque
}

/// The depth test of a pipeline.
@derive(Copy, Eq)
pub struct DepthTest {
    pub format: Format = Format.Depth32
    pub pass: Compare = Compare.Less
    pub write: bool = true
}

@derive(Copy, Eq, Show)
pub enum Primitive { Triangles, TriangleStrip, Lines, LineStrip, Points }

/// Which side of a triangle is skipped. The front runs anticlockwise on screen.
@derive(Copy, Eq, Show)
pub enum Cull { None, Front, Back }

/// The stage a shader runs in.
@derive(Copy, Eq, Show)
pub enum Stage { Vertex, Fragment, Compute }

/// One compiled shader for every backend, with the number of resources it uses. `tools/shaders`
/// writes functions that return these, so nobody counts bindings by hand.
@derive(Eq)
pub struct Shader {
    pub name: str
    pub stage: Stage
    /// For Direct3D 12.
    pub dxil: Vec<u8>
    /// For Vulkan.
    pub spirv: Vec<u8>
    /// Metal source for SDL on macOS, made by the optional `tools/shaders/metal.py` build step.
    pub msl: str = ""
    /// Why Slang could not translate this shader to Metal. Other backends can still use it.
    pub msl_why: str = ""
    /// For WebGPU. Empty when this shader has no portable translation; `wgsl_why` says why.
    pub wgsl: str = ""
    /// Why Slang could not translate this shader to WGSL. Other backends can still use it.
    pub wgsl_why: str = ""
    /// Looks up generated WGSL in `engine/wgpu`. Games that do not use that package carry only this key.
    pub wgsl_key: str = ""
    pub samplers: u32 = 0
    /// Read-only storage textures and buffers.
    pub textures: u32 = 0
    pub buffers: u32 = 0
    /// Storage textures and buffers a compute shader writes.
    pub write_textures: u32 = 0
    pub write_buffers: u32 = 0
    pub uniforms: u32 = 0
    /// The same shader for a card that answers rays itself, for Vulkan. It is used when a ray scene is bound as storage
    /// buffer `ray_slot`, and `spirv` when an ordinary buffer is. Empty for a shader that casts no rays.
    pub rays: Vec<u8> = []
    pub ray_slot: u32 = 0
    /// The size of one compute workgroup.
    pub threads: [u32; 3] = [1, 1, 1]
}

/// Everything a draw needs apart from its resources.
@derive(Eq)
pub struct GraphicsSpec {
    pub vertex: Shader
    /// `depth_fs()` when the pass writes only depth.
    pub fragment: Shader
    pub slots: Vec<VertexSlot> = []
    pub outputs: Vec<Output> = []
    pub depth: Option<DepthTest> = .None
    pub primitive: Primitive = Primitive.Triangles
    pub cull: Cull = Cull.None
    /// For things that are mirrored: the corners of a triangle run clockwise when its front is seen, and not against the
    /// clock. `cull` and `SV_IsFrontFace` go by it.
    pub mirrored: bool = false
    pub samples: u32 = 1
    pub wireframe: bool = false
    /// Pushes depth away from the eye, for shadow maps: a constant part, and a part that grows with
    /// the slope of the surface.
    pub bias: f32 = 0.0
    pub slope_bias: f32 = 0.0
}
```
