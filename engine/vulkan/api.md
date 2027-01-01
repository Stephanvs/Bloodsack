# API of `vulkan`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

The engine's own Vulkan backend for `engine/gpu`. The comment in [`package.blood`](package.blood) says how to begin. These are the 7 types and 20
functions of the package, in the namespace `vulkan`.

| File | What it holds |
|---|---|
| `calls` | The Vulkan functions that the loader exports by name: everything in Vulkan 1.0 to 1.3 and the swapchain |
| `driver` | `gpu.Driver` through Vulkan, beside another driver |
| `guarded` | The only place that calls Vulkan through an address |
| `messages` | What the validation layer and the driver complained about |
| `open` | Opening a card: the loader, an instance, the messenger, and a device with one queue |
| `preparation` | Only vkCreate*Pipelines crosses the worker boundary |
| `system` | What the backend needs from the system: the loader, C memory and a lock |
| `trace` | Writes every Vulkan call that matters into a file, for `judge.py` to go through afterwards |

## `calls.blood`: The Vulkan functions that the loader exports by name: everything in Vulkan 1.0 to 1.3 and the swapchain

```blood
/// What the backend calls. `Loaded` hands it to the loader, and `pretend_tests.blood` has a card in memory in its place,
/// because Blood lets no layer stand in for a C library.
pub service Vk {
    /// Loads the Vulkan entry points. A simulated driver supplies its own and needs no system loader.
    fn load() -> bool;
    fn instance_version(mut out: u32) -> i32;
    fn count_layers(mut n: u32, none: u64) -> i32;
    fn list_layers(mut n: u32, mut out: [LayerProperties]) -> i32;
    fn count_instance_extensions(layer: u64, mut n: u32, none: u64) -> i32;
    fn list_instance_extensions(layer: u64, mut n: u32, mut out: [Extension]) -> i32;
    fn create_instance(info: InstanceInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_instance(x: u64, allocator: u64);
    fn instance_address(instance: u64, name: std.ffi.CStr) -> u64;
    fn device_address(device: u64, name: std.ffi.CStr) -> u64;
    fn list_cards(instance: u64, mut n: u32, mut out: [u64]) -> i32;
    fn card_properties(card: u64, mut out: Properties);
    /// Also what is chained to it.
    fn card_properties2(card: u64, mut out: Properties2);
    fn card_features(card: u64, mut out: Features2);
    fn card_memory(card: u64, mut out: MemoryProperties);
    fn card_queues(card: u64, mut n: u32, mut out: [QueueFamily]);
    fn card_format(card: u64, format: u32, mut out: FormatProperties);
    fn card_image(card: u64, format: u32, shape: u32, tiling: u32, usage: u32, flags: u32, mut out: ImageProperties) -> i32;
    fn count_extensions(card: u64, layer: u64, mut n: u32, none: u64) -> i32;
    fn list_extensions(card: u64, layer: u64, mut n: u32, mut out: [Extension]) -> i32;
    fn create_device(card: u64, info: DeviceInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_device(x: u64, allocator: u64);
    fn get_queue(device: u64, family: u32, index: u32, mut out: u64);
    fn wait_idle(device: u64) -> i32;

    fn create_buffer(device: u64, info: BufferInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_buffer(device: u64, x: u64, allocator: u64);
    /// Where the card finds it.
    fn buffer_address(device: u64, info: BufferAddress) -> u64;
    fn buffer_needs(device: u64, x: u64, mut out: Requirements);
    fn bind_buffer_memory(device: u64, x: u64, memory: u64, offset: u64) -> i32;
    fn create_image(device: u64, info: ImageInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_image(device: u64, x: u64, allocator: u64);
    fn image_needs(device: u64, x: u64, mut out: Requirements);
    fn bind_image_memory(device: u64, x: u64, memory: u64, offset: u64) -> i32;
    fn create_view(device: u64, info: ViewInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_view(device: u64, x: u64, allocator: u64);
    fn create_sampler(device: u64, info: SamplerInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_sampler(device: u64, x: u64, allocator: u64);
    fn allocate(device: u64, info: MemoryInfo, allocator: u64, mut out: u64) -> i32;
    fn free_memory(device: u64, x: u64, allocator: u64);
    fn map(device: u64, memory: u64, offset: u64, bytes: u64, flags: u32, mut out: Option<Address>) -> i32;

    fn create_module(device: u64, info: ModuleInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_module(device: u64, x: u64, allocator: u64);
    fn create_set_layout(device: u64, info: SetLayoutInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_set_layout(device: u64, x: u64, allocator: u64);
    fn create_layout(device: u64, info: LayoutInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_layout(device: u64, x: u64, allocator: u64);
    fn create_template(device: u64, info: TemplateInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_template(device: u64, x: u64, allocator: u64);
    fn create_set_pool(device: u64, info: SetPoolInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_set_pool(device: u64, x: u64, allocator: u64);
    fn reset_set_pool(device: u64, x: u64, flags: u32) -> i32;
    fn allocate_set(device: u64, info: SetInfo, mut out: u64) -> i32;
    fn update_set(device: u64, set: u64, template: u64, data: [u64]);
    fn create_graphics(device: u64, cache: u64, n: u32, info: GraphicsInfo, allocator: u64, mut out: u64) -> i32;
    fn create_compute(device: u64, cache: u64, n: u32, info: ComputeInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_pipeline(device: u64, x: u64, allocator: u64);

    fn create_pool(device: u64, info: PoolInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_pool(device: u64, x: u64, allocator: u64);
    fn reset_pool(device: u64, x: u64, flags: u32) -> i32;
    fn allocate_commands(device: u64, info: CommandsInfo, mut out: u64) -> i32;
    fn begin(c: u64, info: BeginInfo) -> i32;
    fn end(c: u64) -> i32;
    fn create_semaphore(device: u64, info: SemaphoreInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_semaphore(device: u64, x: u64, allocator: u64);
    fn semaphore_value(device: u64, x: u64, mut out: u64) -> i32;
    fn wait_semaphores(device: u64, info: SemaphoreWait, ns: u64) -> i32;
    fn submit(queue: u64, n: u32, info: SubmitInfo, fence: u64) -> i32;

    fn create_queries(device: u64, info: QueryInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_queries(device: u64, x: u64, allocator: u64);
    fn reset_queries(c: u64, pool: u64, first: u32, n: u32);
    fn write_clock(c: u64, stage: u64, pool: u64, query: u32);
    fn read_queries(device: u64, pool: u64, first: u32, n: u32, bytes: std.ffi.CSize, mut out: [u64], stride: u64, flags: u32) -> i32;
    fn barrier(c: u64, info: Dependency);
    fn fill_buffer(c: u64, to: u64, offset: u64, bytes: u64, word: u32);
    fn copy_buffer(c: u64, from_: u64, to: u64, n: u32, pieces: [BufferPiece]);
    fn copy_to_image(c: u64, from_: u64, to: u64, layout: u32, n: u32, how: ImageCopy);
    fn copy_from_image(c: u64, from_: u64, layout: u32, to: u64, n: u32, how: ImageCopy);
    fn blit(c: u64, from_: u64, from_layout: u32, to: u64, to_layout: u32, n: u32, how: BlitPiece, filter: u32);
    fn begin_rendering(c: u64, info: RenderingInfo);
    fn end_rendering(c: u64);
    fn bind_pipeline(c: u64, point: u32, x: u64);
    fn bind_sets(c: u64, point: u32, layout: u64, first: u32, n: u32, sets: [u64], offset_count: u32, offsets: [u32]);
    fn bind_vertices(c: u64, first: u32, n: u32, buffers: [u64], offsets: [u64]);
    fn bind_indices(c: u64, buffer: u64, offset: u64, type_: u32);
    fn set_viewport(c: u64, first: u32, n: u32, v: Viewport);
    fn set_scissor(c: u64, first: u32, n: u32, r: Rect);
    fn draw(c: u64, vertices: u32, instances: u32, first_vertex: u32, first_instance: u32);
    fn draw_indexed(c: u64, indices: u32, instances: u32, first_index: u32, base_vertex: i32, first_instance: u32);
    fn draw_indirect(c: u64, args: u64, offset: u64, n: u32, stride: u32);
    fn draw_indexed_indirect(c: u64, args: u64, offset: u64, n: u32, stride: u32);
    fn dispatch(c: u64, x: u32, y: u32, z: u32);
    fn dispatch_indirect(c: u64, args: u64, offset: u64);

    fn create_surface(instance: u64, info: SurfaceInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_surface(instance: u64, x: u64, allocator: u64);
    fn surface_works(card: u64, family: u32, surface: u64, mut out: u32) -> i32;
    fn surface_limits(card: u64, surface: u64, mut out: SurfaceLimits) -> i32;
    fn surface_formats(card: u64, surface: u64, mut n: u32, mut out: [SurfaceFormat]) -> i32;
    fn surface_modes(card: u64, surface: u64, mut n: u32, mut out: [u32]) -> i32;
    fn create_swapchain(device: u64, info: SwapchainInfo, allocator: u64, mut out: u64) -> i32;
    fn destroy_swapchain(device: u64, x: u64, allocator: u64);
    fn swapchain_images(device: u64, x: u64, mut n: u32, mut out: [u64]) -> i32;
    fn acquire(device: u64, x: u64, ns: u64, semaphore: u64, fence: u64, mut index: u32) -> i32;
    fn present(queue: u64, info: PresentInfo) -> i32;
}

/// The real one.
pub layer Loaded: Vk needs { Exports, System }

/// The same functions under their C names. Only `Loaded` calls them.
pub extern service Exports {





    // private state
}
```

## `driver.blood`: `gpu.Driver` through Vulkan, beside another driver

```blood
/// What a game names in `main` after `platform.Native`.
pub bundle Backend = { Libraries, CompileCalls, Compiler, Beside }

/// The C functions of the loader, of C's own library and of Windows.
pub bundle Libraries = { System, Exports, Loaded, Guarded, RaysByAddress }

/// Takes every call whose number is of this backend and hands the others to the driver below. So one
/// program can open the card through Vulkan or through SDL, and no pass knows which.
pub layer Beside: gpu.Driver, gpu.PipelinePlanning, platform.Cards needs { gpu.Driver, gpu.PipelinePlanning, platform.Cards, platform.Sdl, System, Vk, Guarded, RayCalls }
```

## `guarded.blood`: The only place that calls Vulkan through an address

```blood
pub fn create_messenger_through(f: u64, instance: u64, info: MessengerInfo, mut out: u64) -> i32
pub fn destroy_messenger_through(f: u64, instance: u64, x: u64)
pub fn send_message_through(f: u64, instance: u64, severity: u32, types: u32, data: MessageData)
pub fn name_object_through(f: u64, device: u64, info: NameInfo) -> i32
pub fn begin_label_through(f: u64, c: u64, info: LabelInfo)
pub fn end_label_through(f: u64, c: u64)
pub fn fault_info_through(f: u64, device: u64, mut counts: FaultCounts, info: u64) -> i32
pub fn set_mark_through(f: u64, c: u64, number: u64)

/// `out` is the address of 32 `Mark`s.
pub fn read_marks_through(f: u64, queue: u64, mut n: u32, out: u64)
pub fn make_rays_through(f: u64, device: u64, info: RaysInfo, mut out: u64) -> i32
pub fn drop_rays_through(f: u64, device: u64, x: u64)

/// 1 says that the card builds, and not the processor.
pub fn size_rays_through(f: u64, device: u64, info: RaysBuild, counts: u64, mut out: RaysSizes)
pub fn find_rays_through(f: u64, device: u64, info: RaysAddress) -> u64
pub fn build_rays_through(f: u64, c: u64, info: RaysBuild, ranges: u64)

/// The functions above under their C names. `f` is the address that `vkGetInstanceProcAddr` or
/// `vkGetDeviceProcAddr` gave, and must not be 0.
pub extern service Guarded {
    // private state
}

/// The calls for rays. `Opened` has their addresses. They are a service of their own, so that the card in memory of
/// `pretend_tests.blood` can answer them too.
pub service RayCalls {
    fn make_rays(o: Opened, info: RaysInfo, mut out: u64) -> i32;
    fn drop_rays(o: Opened, x: u64);
    /// How much memory a build takes. `counts` is the address of the most triangles or things of each part.
    fn size_rays(o: Opened, info: RaysBuild, counts: u64, mut out: RaysSizes);
    /// Where the card finds it.
    fn find_rays(o: Opened, what: u64) -> u64;
    /// `ranges` is the address of the address of one `RayRange` for each part.
    fn build_rays(o: Opened, c: u64, info: RaysBuild, ranges: u64);
}

/// The real ones.
pub layer RaysByAddress: RayCalls needs { Guarded }
```

## `messages.blood`: What the validation layer and the driver complained about

```blood
/// Where messages are kept. One serves every device of the layer, so a test can read what was said after it closed a GPU.
/// `at` is an address in C memory.
@derive(Copy)
pub struct Messages { pub at: u64 }

/// Vulkan calls this for every message, on whatever thread made the mistake. It keeps the text in C
/// memory behind a lock, so no Blood value is shared between threads. 0 lets the call go on.
pub fn on_message(_severity: u32, types: u32, data: MessageData, user: Address) -> u32 needs { System }

/// Room for messages, with nothing in it.
pub fn Messages.open() -> Messages needs { System } fails { gpu.Error }

/// Mistakes and slow paths so far, oldest first.
pub fn Messages.mistakes(m: Messages) -> Vec<str> needs { System }

/// What the loader said about the drivers and overlays of this computer. It is no fault of the engine.
pub fn Messages.about_computer(m: Messages) -> Vec<str> needs { System }
```

## `open.blood`: Opening a card: the loader, an instance, the messenger, and a device with one queue

```blood
/// How a card opens.
@derive(Copy)
pub struct Options {
    /// Turns the layer `VK_LAYER_KHRONOS_validation` on when it is installed.
    pub debug: bool = false
    /// Marks the work of every list where the card can remember marks, so that a lost card can say which shader it
    /// was in. `debug` does it too.
    pub trace: bool = false
    /// Submits every pass by itself and waits until the card is done with it. It is slow. A pass that hangs or loses the
    /// card is then known by its name, and a barrier that is missing cannot hide: the picture must be the same with and
    /// without it.
    pub step: bool = false
}

/// Whether a number of the contract belongs to this backend.
pub fn is_ours(id: u64) -> bool

/// Opens the best card that has the required Vulkan version, queue and shader features, preferring hardware.
/// `welcome` takes the result, which is an address. The error says why this computer cannot, so a caller
/// can use SDL instead.
pub fn open(messages: Messages, how: Options) -> u64 needs { System, Vk, Guarded } fails { gpu.Error }
```

## `preparation.blood`: Only vkCreate*Pipelines crosses the worker boundary

```blood
/// A stateless compiler for this backend, over the compiler of the backend below it.
pub layer Compiler: gpu.PipelineCompiler needs { gpu.PipelineCompiler, CompileCalls }
```

## `system.blood`: What the backend needs from the system: the loader, C memory and a lock

```blood
/// The Windows loader, a lock, the C heap, and `memcpy` once for every type that Vulkan reads through a
/// pointer, because an `extern service` cannot be generic.
pub extern service System {



    // private state
}
```

## `trace.blood`: Writes every Vulkan call that matters into a file, for `judge.py` to go through afterwards

```blood
/// Hands every call on and writes it down. The folder must be there.
pub layer Traced(folder: str): Vk, RayCalls needs { Vk, RayCalls, System }
```
