# WebGPU fit and native experiment

The [browser startup investigation](webgpu-startup.md) now records six repeated
cold/warm pairs after async preparation, recovery and captions. The measured
starter reaches the game in 2.385 s cold and 0.382 s warm medians, with full
light at 4.533 s cold and a largest observed basic-to-full compositor gap of
66.667 ms. The timer follows the guarded offscreen picture through its canvas
copy. Earlier 16 to 18 second startup and compilation-only numbers remain in
the history there.

Base: ef1ed50cd1a7b4887757f1ad8031dcdeaac70bffb2dff39d791804300e699cc1.
Swarm and the solid 3D gallery have been drawn and compared on Windows and Linux.
The latest shader audit below uses base a367b344b6096978ae5a87689588d476b09e769afcc39cb03a4bcd094ec388d0; earlier tables record the earlier experiment stages.
The contract currently has 60 calls (counted from gpu.Driver), not 75.

## Choice of boundary

Use the released wgpu-native C API behind our own flat host ABI. Do not make Blood
code depend on webgpu.h structures or callbacks. A JavaScript host must answer
the same ABI. Numbers identify objects; words describe resources and commands;
byte ranges carry WGSL and uploads. The host does no blocking wait or map.

Bones demonstrates precisely this split, but its rhi.Host is not gpu.Driver. It
has global device state, its own handles, layouts and command words, plus fonts,
video and platform coupling. Adapting that entire service adds two resource
models and more API than using WebGPU directly. Its web/host.js helps as worked
examples of requestDevice limits, async mapAsync tickets, compilation diagnostics,
object tables, command decoding, and loss handling. Those ideas fit. Its DOM,
asset loading, scheduling, video, shader dress/part and adaptive quality policy
belong to other slices and must not enter this driver. Code copied from it needs
the notice required by COMMON.md; no Bones code has been copied yet.

## Every call

| Contract calls | Mapping and cost |
|---|---|
| caps, supports, takes_samples | Query enabled features and device limits, plus WebGPU's per-format rules. Report real lower limits. WebGPU core has 4 bind groups, 8 storage buffers/stage, 4 storage textures/stage, 16 sampled textures and samplers/stage, 12 uniform buffers/stage, 8 colour attachments, and 32 colour bytes/sample. Not every adapter meets our 8 storage textures assumption. 1/4 sample counts are the portable ones; 2/8 must be refused. |
| now_ns | CPU monotonic clock, browser performance.now in nanoseconds. Browser timer precision is lower; not a GPU clock. |
| wait | No synchronous browser implementation. Native Blood wrapper may poll completion and yield between polls. Browser returns without blocking, with the semantic gap documented; never spin on a Promise. Callers requiring completion must use tickets and return to the event loop. |
| close, lost | Release device and tables; device.lost callback sets sticky lost state. Host callbacks stay outside Blood. |
| make_buffer | createBuffer; round up to copy alignment and include COPY_SRC/COPY_DST. VERTEX/INDEX/INDIRECT/STORAGE map. Storage binding size and total allocation limits must be checked. |
| make_texture | createTexture; arrays, cube views and 3D views map. BC requires texture-compression-bc. Depth32Stencil8 requires its feature. No generic formatless storage images. Shader storage element type and format must agree. R16/RG16 storage and several packed formats have no portable WebGPU storage equivalent. |
| make_sampler | createSampler; clamp/repeat/filter/compare map; anisotropy integer and clamped to 16. |
| make_pipeline, make_compute | WGSL modules and explicit pipeline/bind-group layouts. No wireframe in WebGPU core; refuse named request. WGSL type layout must be proved against the bytes we currently upload. Reflection is needed for formats, access, view dimensions and minimum buffer sizes, not just counts. |
| make_staging, map, put_bytes, put_f32, put_u32, unmap | CPU-owned staging bytes, synchronously addressable without a GPU map. copy_in later snapshots them into queue writes or an upload buffer. Browser uses linear wasm memory. Do not return an address of a mapped GPU buffer. Keep native addresses and wasm offsets on their respective sides. |
| make_ray_shape, make_ray_scene | Fail with a named unsupported error, Caps.rays=false. The software tree paths in engine/rays remain usable. Released wgpu-native has no portable hardware rays; Bones' custom rays extension is not the pinned prebuilt. |
| label, drop | Object label/release. WebGPU retains submitted references; CPU tables must not recycle a handle into another live recording. Device ownership bits and pass-0 no-op semantics must survive the adapter. |
| read_buffer, read_texture | Native: wrapper starts a ticket and polls with CPU yield, then takes bytes. Browser: fail with a named asynchronous-readback explanation; cannot truthfully return bytes from a pending Promise. Textures need 256-byte padded rows stripped on return. Depth/stencil copy restrictions also apply. A future async texture ticket is needed in the public contract. |
| start_read, is_read, finish_read | copyBufferToBuffer to MAP_READ staging, mapAsync, poll ticket, copy bytes and release. finish_read must only take a ready ticket in a browser and otherwise fail; current contract promises it waits, which is an explicit semantic gap. gpu.Readback.take already checks readiness; Readback.wait and Download.finish need adaptation. |
| begin, submit | createCommandEncoder, finish, queue.submit. submit(wait=true) is a native wrapper convenience; browser must fail before submit or expose pending completion instead of claiming synchronous completion. gpu.Driver.submit can fail, unlike wait. |
| lend_picture | getCurrentTexture via host surface/canvas. Native surface configuration lives entirely in C. Zero-sized window returns None. Only 8-bit surface format is not enough: preserve sRGB view conversion. |
| copy_in, copy_buffer | queue.writeBuffer/writeTexture or copy commands. 4-byte buffer alignment and texture row/block alignment need repacking. Queue writes cannot overwrite shared uniform data for an earlier draw in the same submission. |
| build_rays, place_rays | Recording error on submit: unsupported hardware rays. No silent emulation of handles of a ray scene. Software rays use ordinary compute and buffers instead. |
| make_mips, blit | No direct WebGPU blit/mipmap command. Draw fullscreen triangles into each mip or destination using internal WGSL; same-format unscaled copies can use copyTextureToTexture. Adds pipelines and per-mip views, and cannot work for every depth/integer/BC format. |
| uniform_f32, uniform_u32 | No portable push constants. Snapshot bytes at each change into a per-list uniform upload arena, align offsets to minUniformBufferOffsetAlignment (normally 256), bind a range before each draw/dispatch. Preserve uniforms across passes. Queue.writeBuffer to one reused offset is wrong. Cost: at least one aligned slice per distinct snapshot, bind groups or dynamic offsets, upload and lifetime bookkeeping. |
| time_groups, group_times | Initially timestamps=false and empty results. Optional timestamp-query needs query sets, resolves, async readback, and restricted placement of timestamps. |
| group, end_group | pushDebugGroup/popDebugGroup on encoder/pass; balance when switching scopes. No GPU wait. |
| begin_render, end_render | beginRenderPass/end; clear/load/store/resolve map. Depth resolve is not directly available. Render target byte limits and read/write aliasing can reject existing passes. |
| bind | setPipeline; delay group construction until draw so independently bound resources and uniform snapshots combine correctly. |
| viewport, scissor | setViewport/setScissorRect; clamp negative/outside scissors to the attachment before converting to unsigned words. |
| bind_vertices, bind_indices | setVertexBuffer/setIndexBuffer; vertex layouts map, first-instance works for direct draws. |
| bind_textures | Split each Slang combined sampler into a texture binding plus sampler binding. One portable plan is resource n at binding 2*n, sampler at 2*n+1; keep original stage groups 0/1 vertex and 2/3 fragment, compute groups 0 read, 1 write, 2 uniforms. At most four groups. Prove what Slang emits before freezing this plan. |
| bind_storage_textures | Read-only Texture.Load becomes sampled texture binding with textureLoad, not a storage image if possible. Storage access and element formats require shader-specific metadata. Depth is texture_depth_2d, integers texture_2d<u32>, nonfilterable float formats need unfilterable-float layouts. |
| bind_buffers | Read-only storage buffer bindings, stage visibility as declared. Binding windows cannot exceed maxStorageBufferBindingSize. |
| draw, draw_indexed | draw/drawIndexed map. Primitive restart fixed-index rules differ for strips. |
| draw_indirect | drawIndirect/drawIndexedIndirect in a loop for count. No portable multidraw/count extension. Nonzero firstInstance requires indirect-first-instance, or application fallback. |
| begin_compute, bind_compute, dispatch, dispatch_indirect, end_compute | Compute passes and bindings map. Pass boundaries must respect WebGPU usage scopes, texture read/write alias restrictions, workgroup sizes and storage limits. There is one public queue, no async compute. |

## Unchanged game: the concrete risks

The 2D game world can remain unchanged. Platform choice and dependencies change,
as for vulkan.Backend. The renderer and GPU bridge need WGSL and binding metadata.
The full 3D renderer's five HDR/surface attachments may exceed the core 32-byte
colour limit. Request the adapter limit or use another pass layout. Shader
translation success alone does not establish pipeline compatibility or matching
arithmetic: WGSL cannot promise the current precise floating-point contract.

The existing gallery tolerance is at most 1 pixel in 1000 differing by more than
6/255 in any channel. The measured 2D results are recorded below.

The browser keeps one wasm session across device loss. It drops the old display
and retained graphics, attaches a fresh driver using the same layer table,
reloads image data and redraws its last scene and original UI without advancing
the world. New resources, pipelines and sizes draw offscreen until validation
accepts them; ordinary frames draw straight into the canvas in the same submit.
Repeated real-device and invalid-pipeline picture checks, plus presentation
and RGBA-copy measurements, are in [the web proof notes](../../tools/web/README.md#graphics-recovery-and-presentation).

## Native dependency

Read, do not run Bones tools/fetch-native.sh. Its release is wgpu-native
v29.0.1.1. Windows x86_64 MSVC archive SHA-256:
7e67d7445c42aeb85e30f88930fd8d7d83ee769e3390aeb1ada75ebf3cf78132.
Linux x86_64 archive SHA-256:
95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a.
Fetch into this experiment's own directory, verify before use; no cache cleanup,
SDL rebuild, system install or removal of anybody else's files.

The experiment investigates a browser/portable backend alongside the
native backend, not a replacement for Vulkan. Shader translation and actual
2D/3D pictures decide whether to adopt it. Hardware rays and synchronous browser
reads cannot meet the existing complete contract unchanged.


## Measured 2D result

The unchanged `swarm.Swarm` was stepped 30 times, holding D and fire. The test
loads the three actual `first_light.swarm.pictures()` images before drawing.
A second scene is `gallery.flat()` with its sheet loaded, plus Multiply and
Screen sprites. It covers sheet regions, turned/mirrored sprites, shapes,
world and UI text, layers, and Cover/Add/Multiply/Screen blending.

Each scene was drawn at 480x270 first on Direct3D 12 and then on wgpu-native,
with one new device/renderer per capture. Both pairs matched every RGBA byte:
0 of 129600 pixels exceeded 6/255, maximum channel difference 0. Removing the
sprite images from Swarm changes more than 50 pixels beyond the threshold, so
missing assets cannot satisfy this comparison. Pictures are written by
`engine/wgpu/driver_tests.blood` to `.scratch/wgpu` and are not golden fixtures.
This was a picture check, not a measurement of GPU time.

The native host also passed a 16-byte upload/readback test and a CPU uniform
snapshot test. A deliberately invalid helper interpolation annotation was
rejected by Naga, while all 31 renderer modules were accepted after the narrow
cleanup. Full verification remains pending CI.

## Shader results and cost of gaps

Pinned Slang v2026.24.2 translated 119 of 158 entry points in the seven requested
packages. These are compiler results, not promises that every pipeline fits.

| Package | Translated | Refused |
|---|---:|---:|
| render | 31 | 0 |
| lens | 18 | 1 |
| light | 29 | 3 |
| air | 8 | 11 |
| vfx | 27 | 23 |
| light2 | 5 | 1 |
| gpu depth shader | 1 | 0 |

- Fifteen entries fail because Slang assigns read_write access to RGBA16Float
  storage textures: light 1, air 11, vfx 3. WebGPU needs a concrete storage
  format and a valid access mode. Outputs that only store should use write-only
  declarations. True read/write operations need a supported R32 format or
  separate sampled input and writable output, with another texture and pass;
  storage-buffer emulation adds addressing and conversion work.
- Seventeen entries fail Slang's WGSL capability checks on Interlocked operations:
  lens 1, light 2, vfx 13, light2 1. WGSL itself has 32-bit atomics. The gap is
  the pinned compiler's lowering of these HLSL forms, not absence of WebGPU
  atomics. An explicit atomic buffer or a compiler fix is needed. The official
  release list still names v2026.24.2 as latest; no newer released fix was found.
- Seven vfx entries require `precise`. Slang reports that WGSL ignores that
  qualifier, and warnings are errors. Silencing this would lose the promised
  arithmetic. A different numerical algorithm or a documented tolerance is
  needed before enabling these kernels.

The first 3D attempt failed before drawing because Slang inferred read_write
RGBA32Float for the energy and environment outputs. The WGSL-only declarations
now use `[format("rgba16f")] WTexture2D<float4>` and `.Store`. Native macro
expansion preserves the original declarations and indexed stores. All 70
renderer DXIL/SPIR-V byte strings are unchanged. A second validation error came
from a declared 32-byte uniform block with a 16-byte push. Each snapshot now
reserves and zero-fills its full 256-byte alignment block, without exposing the
next snapshot. The padding regression test fails when that behavior is removed.

## Packaging and recommendation

The first inline experiment added 1,399,185 UTF-8 bytes of WGSL and 32,653 bytes
of compiler diagnostics across those seven packages, before Blood escaping.
That is too much to put in every native game. The generator now writes bodies
and diagnostics only into `engine/wgpu/web_*.blood`. Ordinary shader functions
carry a small `wgsl_key`, and the backend resolves it. A game with no dependency
on wgpu neither links those files nor needs the downloaded native library.

Adopt for portable 2D and continue the 3D experiment alongside existing native
backends. Do not replace Vulkan: hardware rays, precise arithmetic, texture
access/format translation, and browser asynchronous completion still need
separate treatment. Native window and Linux pictures must be reported separately
from these Windows offscreen results.


Before rebasing, the full generated WebGPU registry was 1,673,799 source bytes for 232 entry
points across the workspace. Its keys total 3,799 UTF-8 bytes in ordinary
shader sources. A release build of `first_light.cli.main`, which does not depend
on wgpu, is 1,840,128 bytes both with those keys and with the key initializers
removed. Neither executable contains the WGSL `@binding(` marker. The measured
executable size delta is 0 bytes; the generator's separate package keeps all
WGSL bodies out of that game. The two builds used the same compiler, native
shader bytes and options, with generated files restored afterwards.

After rebasing onto the concurrent renderer additions, the registry has 1,725,837 source bytes for 236 entries. The initial seven-package translation table above records the experiment base, before those four new renderer entries.
Current lookup-key text after the rebase totals 3,868 UTF-8 bytes. Entry counts exclude each registry function's unknown-name fallback.

## Native host lifetime and submission stress

Released object slots are reused with a generation in the handle. A generation
never wraps: a slot is retired when it reaches 32767, preserving refusal of stale
handles. Completion-only tickets are monotonic queue serials with no object
allocation or collection requirement. Present visits at most 32 registered
surfaces rather than walking every resource slot. Blits retain one shader and
sampler, with a pipeline and layout per target format. Close clears all native
pointers; an abandoned asynchronous mapping retains a separate callback signal.

The standalone `engine/wgpu/native_test.py` passed 100000 slot reuses within
four slots and a capacity of 128, checked stale-handle refusal, verified the last
mip's pixels, and checked repeated blit cache reuse. It also checked a pipeline
after releasing its shader handle, an abandoned readback, and repeated queries
after two closes. Four intentional mutations each failed: ignoring generations,
rebuilding the blit pipeline, returning black blit pixels, and retaining the
closed device pointer. The restored source passed. The four Blood wgpu tests
also passed again, with both 2D comparisons still differing by zero bytes.

Three GPU-scheduled samples each submitted 100000 real command buffers,
copying four bytes into the same buffer. The first and last 10000 calls were
timed in each sample, including nonblocking device polling. The table stayed at
five slots, one live resource and capacity 128. First/last mean times in
microseconds were 39.459/36.314, 35.527/44.280 and 46.717/57.429. Median times
were 39.459/44.280 microseconds; the run-to-run variation does not establish a
small timing difference, but removes the previous growth with submission count.
These are CPU submission costs, not GPU rendering times or browser measurements.
Repeating after adding error-count assertions gave 51.411/55.331,
71.276/56.391 and 55.083/87.377 microseconds, with the same bounded counts.
Across all six samples the medians are 49.064/55.861 microseconds. The timing
variation calls for a quieter performance benchmark before claiming a small
speed difference; the resource bounds are asserted on every sample.

The experimental native host still limits a process to 31 opened device
lifetimes and a device to 2147483647 completion serials. Slot generations are
finite and retired slots eventually exhaust the 65535-slot table. These limits
are explicit failures, not handle wraparound. General concurrent use of the
host, cross-device ownership checks in the Blood adapter, and Linux window
surfaces remain follow-up work.


## Native 3D, Windows presentation and Linux pictures

The current renderer has 35 translated entry points. `gallery.solids()` draws
through the unchanged renderer at 480x270. On Windows, its readback differs from
Direct3D 12 by at most 2 channel values, with zero of 129600 pixels over 6/255.
The real Swarm scene and the complete 2D fixture still match every RGBA byte.
All seven focused tests in `wgpu` and `wgpu_check` pass on Windows.

A separate test opens a hidden 480x270 Windows window through `platform.Cards`
and the WebGPU backend. It renders Swarm and solids into an RGBA sRGB texture,
blits to the borrowed window picture, submits and presents. Both source
readbacks remain within tolerance (Swarm maximum 0, solids 2), with no WebGPU or
SDL errors. This exercises the same target-and-blit path as the desktop host.
Picture tests belong to `examples/wgpu_check`, so installed engine packages have
no dependency on examples.

On Linux, the standalone C host checks and six Blood tests pass on lavapipe,
reported as `llvmpipe (LLVM 19.1.7, 256 bits)`, Vulkan, CPU adapter. The Windows
window test is skipped there. Against SDL Vulkan on the same adapter:

| Scene | Pixels over 6/255 | Maximum channel difference |
|---|---:|---:|
| Swarm | 0 / 129600 | 1 |
| 2D gallery | 0 / 129600 | 1 |
| Solids | 0 / 129600 | 0 |

Against the Windows Direct3D 12 PNGs, the Linux WebGPU RGB pictures also pass
`tools/platform/games.py`'s existing interior/edge comparison. Swarm has 37
pixels over 6 and maximum 16; the 2D gallery has 39 and maximum 22; solids has
zero and maximum 3. The first two differences stay at rasterized edges or within
the existing interior tolerance. The same strict count used above permits at
most 129 pixels over 6. These are one capture per scene/backend, not performance
samples. PNGs are scratch artifacts, regenerated by the example tests.

The Linux fetcher verifies the pinned release archive and writes its static
library under the distinct name `libbloodsack_wgpu.a`. This prevents a linker
from choosing the adjacent shared library and needing runtime loader settings.
The checksum remains the pinned release checksum above. No system library is
installed. Offscreen Linux picture checks use `SDL_VIDEODRIVER=offscreen`;
Linux window surfaces and resize are the next separate experiment.

Adopt the portable backend for 2D, and keep basic native 3D available as an
experimental choice. Both native picture goals have passed. Browser 3D, Linux
window surfaces, the remaining shader outputs/atomics/precise arithmetic, and
the lifetime and concurrency limits above still prevent replacing the full
native backends. Full verification remains pending CI.


## Native Linux window and resize

The native host now creates Win32, Xlib or Wayland WebGPU surfaces from SDL's
handles. The native `Fresh` state provider supplies the current drawable size
before each acquisition. Browser `Persistent` state supplies zero, leaving its
host in charge of the canvas. The portable driver still calls only the same
fourteen host functions and does not request SDL. Linux windows select Vulkan
explicitly. Presentation chooses a supported immediate mode when requested,
otherwise FIFO, and a supported alpha mode.

The `wgpu_check.cli.main` program draws Swarm at 480x270, resizes the window,
then draws the solid 3D gallery at 512x288. It verifies the borrowed texture's
actual extent, reads back the RGBA source target used for presentation, and
compares with SDL Vulkan on Linux or Direct3D 12 on Windows. Both targets must
have at most one pixel in a thousand over 6/255, with no SDL or WebGPU errors.
A mutation that froze the native configured extent failed the resized-picture
assertion; the restored implementation passed.

On Windows the hidden resize test passed: zero bad pixels for both frames,
maximum channel differences 0 and 1. The Linux executable was built on the
Linux CPU worker and run in Ubuntu 24.04 under WSLg, first with
`SDL_VIDEODRIVER=x11`, then `wayland`. Both used the software Vulkan ICD and four
lavapipe threads. Each run presented both frames, observed the new drawable and
borrowed texture size, and passed with zero bad pixels and maximum differences
1 and 0. No window exceeded 512x288 points and no audio device was opened. These
are correctness checks, not timing measurements. Other compositors, fractional
scaling, window minimization and GPU recovery have not been tested here.


## Expanded shader audit

The pinned Slang 2026.24.2 generator now translates 156 of 174 requested entries.
This includes the new smoke and 2D bounce shaders on the audit base above.
`python engine/wgpu/shader_test.py --profile native` validates every translated
module with the pinned wgpu-native release. Compute shaders also get real
implicit-layout pipelines; graphics stages get module validation, not a proof of
every graphics pipeline or effect's picture. The separate `baseline` profile
uses WebGPU's default limits and the same available optional features. It runs
on a native software Vulkan adapter and is not a browser test.

| Package | Entries | Slang WGSL | Native module / compute layout | Default-limit module / compute layout |
|---|---:|---:|---:|---:|
| render | 35 | 35 | 35 | 35 |
| lens | 19 | 19 | 19 | 19 |
| light | 32 | 32 | 32 | 31 |
| air | 21 | 21 | 21 | 21 |
| vfx | 53 | 35 | 35 | 35 |
| light2 | 13 | 13 | 13 | 13 |
| gpu (2D) | 1 | 1 | 1 | 1 |
| Total | 174 | 156 | 156 | 155 |

One run of each profile produced these counts. There were no dispatches or
performance measurements in this audit. The software adapter allowed 48
storage textures and 48 storage buffers per stage. The default profile allowed
4 and 8. `light.depth_cs` writes six depth levels, so its implicit compute layout
fails at the default storage-texture limit. Request at least six where the
adapter allows it, or split the depth pyramid into more dispatches and pass
boundaries. It must fail by name on an adapter that cannot fit it.

The source changes preserve all 346 native DXIL and SPIR-V byte strings across
the six changed packages, compared with the audit base. They add WGSL-specific
access declarations and stores, not different native arithmetic. The source
audit found 58 remaining writable image declarations, with 110 indexed stores
and no texel reads from their own output. These now use write-only WGSL images
with explicit storage formats. Including the two renderer outputs already
ported, the set has 60 write-only image declarations and 112 store sites.

Slang could emit uniform-address-space pointer parameters that Naga refused in
`lens.grade_fs` and `light2.places_cs` / `ways_cs`. WGSL-only inlining of the two
helpers removes those parameters. The other targets keep the original helper
forms and identical native bytes.

Three light outputs hold two half-floats: `bounce_share.turns`,
`shade_steady.shine`, and `shade_smooth.smoother_shine`. WebGPU has no RG16Float
storage format. Their WGSL declarations now write RGBA16Float, and the renderer
allocates actual RGBA16Float textures when RG16Float with the planned uses is
unsupported and RGBA16Float is supported. This applies to initial allocation,
kept history, resizing and scene scaling. Metadata, readback size and renderer
memory counts describe the actual wider texture. It costs eight rather than
four bytes per texel, including history, and retains the original half-float
precision. Other backends keep RG16Float. The driver does not secretly change a
public texture's physical format.

`atomic.slangh` uses Slang `Atomic<uint>` for WGSL and preserves native
Interlocked operations. Histogram addition in lens, tile masks and near-light
bounds in light, and the VFX block sum and radix-sort histogram now compile.
These are 32-bit integer buffers or workgroup words with the same sizes and
existing barriers. Their reads use explicit atomic loads. They add no passes or
floating-point reduction. The already-ported light2 block gather stays intact.

### Effects still refused

There are 18 first compiler refusals, all in VFX: 11 mention Interlocked and 7
mention unsupported `precise`. These are first errors, not independent defect
counts. In particular `move_cs` and `bear_cs` also use precise arithmetic, so
fixing their atomics alone will not make them usable.

| Effect and refused entries | What a port requires and costs |
|---|---|
| Particle events and trails: `move_cs`, `drop_cs`, `bear_cs`, `keep_cs`, `join_cs`, `arrive_cs` | Make the packed state counters atomic u32 and replace their reads throughout sibling kernels with explicit loads. Preserve the old value returned by append/pop operations, event capacity and trail ownership. The 32-bit buffer ABI can stay; many shared helper accesses change. `move` and `bear` also need the exact-arithmetic work below. A gather alternative needs event/trail marks, prefix sums and more dispatches and scratch memory. |
| Particle lights: `merge_lamps_cs` | Atomic u32 merged cells and counters, including compare-exchange, min/max and integer accumulation. Clear/list/grid helpers must read the atomic representation explicitly. Preserve compare-exchange retry behavior and the bounded probe sequence. A gather instead visits particles per cell or sorts them first, adding work or passes. Particle light merging is unavailable until this is done. |
| Particle models: `solids_cs` | Atomic indirect instance counters with old-value return and the matching decrement when a model's room is full. Update the clear/read helpers for the same word buffer. Model instances remain unavailable; the 32-bit indirect argument layout can stay. |
| Volume smoke: `collect_puffs_cs`, `count_box_cs`, `list_puffs_cs` | Atomic ordered-float bounds and block/list counters in the shared puffs buffer. Convert the many non-atomic reads in puff/box helpers and sibling density, shade and fill shaders. The prefix-sum and radix histogram primitives now translate. A gather needs a bounded per-block particle scan or extra sorted lists. GPU volume smoke remains unavailable, including its sun-shade lists. |
| Particle budgets: `want_cs`, `share_cs`, `thin_cs`, `count_cs`, `size_up_cs`, `dress_cs`; particle vertex placement: `quad_vs` | WGSL does not preserve the precise floating-point contract used to match the CPU's particle counts, births and placement. Removing the qualifier would accept a different computation. Preserve it through integer/explicit exact arithmetic with extra operations and tests against the CPU, or deliberately change that contract in a separate design. This port does neither. |

VFX constructs its simulator and painter with these pipelines, so some accepted
VFX modules do not by themselves make a complete particle effect usable. The
ordinary renderer, lighting, atmosphere, lens and 2D shader translation counts
are separate from that unresolved VFX path. Hardware ray queries remain
unsupported; a shader's software-tree form is the portable one.

### Refusal and verification

A pass that cannot create its pipeline fails drawing and adds its actual pass
name, shader operation and original driver reason to `Renderer.problems()`.
Repeated failed frames keep one line, and `clear_problems()` clears it. Failures
before recording a pass are retained too. The native desktop acquires and blits
a window picture only after drawing succeeds, so a failed effect leaves the
last complete window picture. Recorded offscreen work is still returned through
normal submit, as the current GPU contract requires. A browser that draws into
an already acquired canvas must discard that submission in its host; it cannot
rely on `Commands.refuse` to cancel driver work.

The physical-format test executes real compute writes, reads every half-float
pair back, and checks initial allocation, history, a scale change and resize.
Scaling must retain its fixed-size buffer. The simulator checks that a backend
with RG16 storage keeps that format. Six intentional breaks were caught by
executed tests: initial widening, rescale widening, the named diagnostic,
failed-frame presentation, the read binding mask limit and reversed WGSL
attribute order. Sources were restored after each break.

The native resource-attribute scanner now accepts either adjacent annotation
order, including a newline between them. The generator's canonical attributes
remain its input convention; this is not a general WGSL reflection library.
The driver also limits advertised bindings to its own host tables: 16 resources
per class, eight uniform slots, and 32 combined read-resource slots. Shader
creation refuses those limits and the device's combined storage-buffer limit
before indexing host tables. This is not a full optional-format capability or
cross-device ownership audit.

At the first shader handover, all nine WebGPU/package picture tests passed on Windows:
Swarm and 2D gallery have zero differing pixels; solids has zero pixels over
6/255, maximum difference 2. Hidden-window resize also passes with zero pixels
over 6, maximum differences 0 and 1. The dedicated failed-effect desktop test
passes. The final package test status on Linux is recorded at handover; full
repository verification remains pending CI.

Adopt for some platforms: portable 2D and basic 3D are proven natively; keep
WebGPU experimental for richer effects and the browser renderer rollout. Retain
Direct3D 12 and Vulkan for the full native feature set. Shader acceptance is
encouraging evidence for light, air and lens, but is not a claim that every one
of their effects has matching pixels in a browser.


## What has a proven picture

This table separates accepted shader modules from effects whose actual bindings
and pictures have been checked. The expanded module audit alone is not a
working-effect claim.

| Effect | Modules accepted | Picture proven through WebGPU |
|---|---|---|
| Swarm and 2D gallery | Yes | Windows against Direct3D 12, Linux against SDL Vulkan; window resize too |
| Solid 3D gallery, engine passes | Yes | Windows and Linux comparisons and window resize above |
| Smoke crossing a wall and foreground box, engine puffs | Yes for the exercised pipelines | Windows exact first frame at time 0 and 480x270; zero pixels over 6/255, maximum difference 1 against Direct3D 12 |
| A pool over submerged models, including its depth colour copy | Thirteen liquid entries are included in the expanded audit | Windows exact first frame at time 0 and 480x270; zero pixels over 6/255, maximum difference 1 against Direct3D 12 |
| Dynamic light at Low tier with default film, solid and evening galleries | Yes for the exercised pipelines | Windows, three exact 480x270 frames at 0, 1/60 and 2/60 across separate scopes with retained handles; zero pixels over 6/255, maximum differences 1 and 2 against Direct3D 12 |
| Four terrain materials, dig, paint and retained uploads | Yes for the exercised entries | Windows Direct3D12 against headless Edge: six 480x270 frames and a device-recovery redraw all byte-identical; [method and limits](ground-results.md#browser-terrain-and-device-recovery) |
| Other light tiers, longer history, panes and ray-shadow cases | Yes in the module audit | Not yet |
| Other lens choices: mirrors, focus, motion blur and streaks | Yes in the module audit | Not yet |
| Atmosphere, fog and clouds | Yes in the module audit | Not yet |
| 2D lamps and bounce | Yes in the module audit | Not yet |
| Complete GPU particle simulation and drawing | 35 of 53 | No; the remaining atomic and precise arithmetic refusals block it |

The first dynamic-light draw caught a binding problem that the module audit
could not see: Slang's regular `Sampler2D` becomes `texture_2d<f32>`, while the
resource passed for it is a depth attachment. Binding a Depth32Float view then
fails. `depth.slangh` declares the actual depth inputs and raw shadow maps as
WGSL depth textures and reads their nearest clamped texels with integer loads.
The native combined samplers and SampleLevel expressions stay as before. This
covers the annotated light, lens and air shaders; it does not imply pictures
have been tested for all of their choices. Their 144 native byte strings remain
identical. The dynamic-light comparison is a regression test for the original
binding failure.

The lit reference is exactly `gallery.evening()` (and `gallery.solids()` for the
other picture), `light.Dynamic(light.Options { tier: .Low })`, default
`lens.Film`, a fresh renderer at time 0 with `exact = true`, one 480x270 frame,
and no additional images or models. Each capture must have no renderer
problems. Browser comparison of these fixtures is a separate pending proof.


After the depth fix, both validator profiles were repeated on a Vulkan hardware
adapter: 156 accepted modules/compute layouts at native limits, and 155 at
WebGPU defaults, with only the same six-output depth pass over the default
limit. A seventh deliberate break replaced the depth pass with a filtered ordinary
float-texture input; the real lit draw then failed on the actual depth binding.
The restored source passes all ten WebGPU tests, including the lit comparison.

Package-owned test files on Windows pass 103 tests for light and lens, 29 for
air, and 25 for VFX and light2. The earlier broad Linux reaching run included
platform-specific examples and a separate Vulkan link dependency, so it is not
a package verdict. Later Linux test starts were refused by the worker's low-disk
guard. No cleanup was attempted. The previous Linux Swarm/basic-solids and
window proofs remain recorded at their earlier commits; these richer lit
pictures have only been compared on Windows so far.

A browser host must also retain the stateful lighting layer across exports for
a multi-frame dynamic-light claim. Recreating it can allocate its field again
and take the synchronous model-readback path used when a layer joins an existing
renderer. The first-frame fixture does not establish that lifecycle or temporal
history behavior.

`light.keep_dynamic(how)` and `light.drop_dynamic(handle)` now use the same typed
`render.LayerState` retention as menus. Hosts provide
`render.Retained([("light.Dynamic", handle)])` around each `light.Dynamic(how)`
scope. The options must match; closed, wrong-type and differently configured
handles produce named renderer problems. A simulator regression preserves the
lamp buffer and atlas identities and advances frame history from one through
three over three separate scopes. This is a lifecycle test, not a browser
picture or physical allocation measurement.

Every Dynamic tier needs six writable textures in its depth pass. Choosing Low
cannot fix an adapter limit of four. The renderer passes the actual limit to
the plan; below six, Dynamic delegates to basic engine lighting and reports
that bounced light and soft lamp shadows are off. A real WebGPU test forces
the plan budget to four for three frames. It has no Dynamic passes and one
deduplicated explanation. Its first exact evening picture differs from basic
Direct3D 12 lighting by at most 2/255, with zero pixels over 6/255. The card used
has a higher physical limit: this proves the fallback decision and picture,
not execution on a physical four-texture adapter.

For this retention and fallback change, Windows package-owned light and render
tests pass 192/192 and the WebGPU checks pass 13/13. Four intentional faults
are caught: recreate Dynamic state, ignore the invalid-handle/options guard,
ignore the texture budget, and suppress the basic lamps during fallback. The
last fault changes 94,038 pixels beyond tolerance, so the picture test detects
the missing basic light. The original source is restored after every fault.
Fresh 2D and 3D starter projects pass `blood check`; the fresh 3D project also
passes after adding Dynamic to its actual desktop main.

The browser worker found a further limit of native module validation: Dawn in
Edge rejects derivatives under nonuniform control flow in the flat lit and
mask shader variants. That worker owns the WGSL fix and browser picture proof.
Browser shader/pipeline creation can report validation asynchronously, so a
synchronous pipeline-return value alone does not establish successful browser
preparation. These findings do not alter the native picture results above.
Full CI and multi-frame Edge Dynamic pictures remain pending.

## Browser Dynamic construction and later-frame gate

The fresh starter now has an actual Edge proof. `tools/web/starter_3d.py`
creates a new 3D project, adds Dynamic Low to its ordinary desktop main,
checks that main, captures native frames and makes the ordinary browser build.
Its native reference is only a temporary workspace member, so it does not
change the game's dependency and capability boundary. `starter-prove.mjs`
replays twenty fixed-time frames, including the title, Play and movement.
All six 480x270 pictures match Direct3D 12 exactly: 777,600 pixels, maximum
difference zero. All six complete raw state protocol texts match byte for byte.
Reading raw text avoids the debugger's normalization of negative zero in
nested returned objects. Browser profiles, processes and debugging ports are
private to each run and are closed afterwards; test audio is muted.

The device must enable enough colour attachment bytes per sample, as well as
storage textures. The [WebGPU format table](https://www.w3.org/TR/webgpu/#plain-color-formats)
charges RGBA8 and the packed RGB formats eight bytes a sample, despite their
four-byte copy footprint. With component alignment, the engine's five-output
frame costs 36, above the default 32. The browser requests the smaller of the
adapter limit and 128. The driver validates this cost before creating shaders
and reports the pass and enabled budget on refusal. A forced-32 Edge run
confirms a named refusal with no asynchronous GPU errors. Adapters whose real
limit is 32 still need a more compact or split 3D layout; flat rendering stays
available. This is a platform restriction, not a Low Dynamic setting.

For the reproducible starter on this handover source, the delivered response
bodies total 5,325,610 bytes, including 5,284,684 bytes of wasm. Per-response
gzip level 6 and Brotli quality 6 estimates total 1,823,203 and 1,402,496 bytes.
A single new-profile Edge run under the shared GPU turn shows its first
picture at 17,285.5 ms. An earlier build gave 15,987.8 ms. These are individual
functional-proof samples, not a repeated startup result. Startup is the next
gate: three cold profiles and three warm visits, with download, wasm, device,
module, pipeline and first GPU work separated. The target is below 3 seconds
cold and 1.5 seconds warm. Further scene proofs wait for that investigation.

The attachment-limit change passes all eighteen native WebGPU driver and
picture tests and eight JavaScript host tests on Windows. Three deliberate
faults are caught: using copy size for RGBA8's attachment cost, skipping the
budget refusal, and forgetting the browser's required colour limit. Full CI
is pending.

The later-frame defect below is fixed in the native and browser host blend
mapping. Add uses source-alpha/one for colour, and zero/one for alpha.
Multiply uses zero/source-colour for colour and zero/one for alpha. Both keep
the destination alpha, which holds object identities in the ambient texture.
The old mapping reduced every saved identity to 1. Readback of the TAA metadata
found identical depth, locks and thin-surface values across backends, but native
identities such as 0, 181, 520 and 1023 were all replaced by 1 through WebGPU.

With that correction, the default Low Dynamic and Film settings pass the
three-scope, three-frame comparison for both solid and evening scenes. All six
480x270 pictures have zero pixels over 6/255, with maxima 1, 1, 1 and 2, 2, 1.
The shader bytes, depth reads, jitter, history and tolerance stay unchanged.
The earlier diagnostic splits below explain how the blend error was isolated;
they are not rendering downgrades.

The single `WEB_LAYERS` table now includes `light.Dynamic` only when the game's
desktop main provides it. The original constructor text supplies both
`keep_dynamic` and Dynamic, so Low does not silently become High. The same
table selects package folders for compiler-traced shader roots; a layer root
within a selected package also covers bundles such as Film and its Lens.
Options currently must be a qualified literal struct with literal booleans,
numbers and enum values. Local values, function calls and spreads are refused
with the layer's name before exports are made, because a generated export
cannot borrow the desktop main's locals.

A fresh 3D starter with only Dynamic Low added to its main passes the desktop
check and the ordinary browser build. The generated keep and provider calls
contain the identical explicit options. Its delivery has 89 reachable shader
entries and reports 5.3 MB before compression. This is a build result, not an
Edge picture or startup measurement.

The first later-frame gate found a remaining picture difference at 480x270.
Three frames use times 0, 1/60 and 2/60, Low Dynamic and default Film, with exact
rendering. Within each backend, one uninterrupted scope and three separate
scopes with both typed handles retained give byte-identical pictures. Across
Direct3D 12 and SDL Vulkan all six pictures have zero pixels over 6/255, with a
maximum difference of 2. WebGPU's solid frames have 0, 569 and 218 pixels over
6/255, with maxima 1, 22 and 18; the evening frames have 0, 317 and 120, with
maxima 2, 27 and 19. The allowed count remains one pixel in a thousand. This
isolates a later-frame WebGPU rendering defect, rather than a state-retention
defect or a reason to loosen the tolerance.

Turning antialiasing off removes the difference in all three solid frames,
with a maximum of 1. Removing Film does too. Disabling exposure adaptation or
ray shadows leaves the original failure unchanged. Lens steady reads actual
depth through `Frame.whole`, which supplies a sharp sampler; its integer depth
fetches therefore correctly use nearest clamped texels. Jitter and temporal
history were split as recorded above. These diagnostic runs do not establish browser
parity for default temporal antialiasing.

After the blend correction, all sixteen WebGPU driver and picture tests pass on
Windows, including the six retained-frame pictures and the hidden resize
checks. A separate real draw checks fractional-alpha colour and keeps a half-
float object key of 181 through both blend modes. Seven JavaScript host tests
and two Blood browser-host protocol tests pass. Restoring the original native
mapping fails both the colour/alpha and later-frame picture tests. Breaking
only Add alpha or only Multiply alpha also fails the draw regression; restoring
the original browser mapping fails its object-key regression. All original
source is restored after these four controls. Edge 3D pictures and full CI
remain pending.

With temporal antialiasing still enabled but jitter forced to zero, the later
solid frames have 51 and 50 pixels over tolerance, with maxima 14 and 13.
Keeping jitter but disabling only history reuse in `lens_steady` returns all
three frames to zero pixels over tolerance and maximum 1. Thus the remaining
difference is in the temporal history path. These are diagnostic alterations,
not the default behavior offered to a game.

On the Dynamic table handover source, all 112 package-owned sack-tool tests
pass on Windows; one Linux-only case is skipped. Four deliberate faults are
caught: losing the Dynamic row, losing its keep arguments, losing its shader
root, and bypassing the production options guard. The original source is
restored after each fault. API generation writes no files. Full CI is pending.


The shared raw-shadow helpers also have two shader-test consumers in
`far_check` and `light_check`. Their depth declarations and generated test
shaders were updated together. The ten native payload strings in those
fixtures are unchanged too, for 356 unchanged strings across the six engine
packages and these two consumers. Shader freshness passes for the workspace.


## Remaining depth readers, checked at their callers

This audit starts from 909fcd92469e34f0b6f2a3e8f127a476dc3cba30c28b6ffa57d6878150325fef.
A name containing depth does not establish a texture's physical format.

| Reader | What its caller binds | Decision |
|---|---|---|
| render `given_fs` | `Frame.surfaces` binds `f.whole("depth")`, the depth attachment | Use a WGSL depth texture. The module is validated; a custom surface picture is not yet a separate proof. |
| render `puff_fs` | `Frame.through` binds `f.sampled("depth")`, the depth attachment | Use a WGSL depth texture. The smoke-wall picture proves this path. |
| liquid `liquid_depth_cs` | `liquid behind` binds `f.sampled("depth")` and writes `liquid depth` | Use a WGSL depth input and a write-only R32Float output. The pool picture proves the copy. |
| liquid `liquid_fs` | `Picture.paint` binds the R32Float `liquid depth` colour copy | Keep a regular float sampler. It samples between texels, so the current WebGPU path requests optional float32 filtering. A backend without that feature needs manual interpolation or another proven copy format. |
| VFX `crowd` simulation | `Sim.play` binds `Eyes.depth`, the half-size R32Float colour copy, or an R32Float fallback | Keep the regular float sampler. Full GPU VFX is still native only because of the recorded arithmetic and atomic gaps. |
| VFX `quads` drawing | `Painter.quads_into` binds the caller's optional `Behind.depth`, or its R32Float fallback | Mixed inputs need a typed variant or an explicit colour copy for WebGPU. This remains in the blocked native-only VFX path; changing every depth-named sampler to a depth texture would break the fallback. |
| VFX `keep_depth_fs` | `Eyes.see` takes the caller's scene depth and writes the R32Float copy | This is the attachment reader in that VFX chain. It still needs a portable attachment/colour input policy when the complete VFX path is ported. |

The pool and smoke fixtures also compare with their empty counterparts and must
change more than 100 pixels, so agreement cannot be explained by an absent pool
or absent smoke. The two changed engine shader packages preserve all 96 of
their native payload strings against this audit base. Smoke and pool use the
same 1-in-1000 pixels over 6/255 tolerance as the other picture checks.


With liquid added, the requested module audit now has 187 entries: 169 translate
and pass native module/compute-layout validation, and 168 pass with WebGPU
default limits and the same available optional features. All thirteen liquid
entries pass both profiles. The only limit failure remains `light.depth_cs`.
The two new negative controls restore a filtered float input for `puff_fs` and
`liquid_depth_cs`; both fail on their actual depth binding. Original registries
are restored after each case. The API generator writes no changes for the new
example fixture functions.


On the smoke/pool handover source, all 156 package-owned render and liquid tests
pass on Windows. All twelve WebGPU tests pass, including the previous 2D,
solids, exact lit scenes, format fallback and hidden resize checks. Shader
freshness passes. Full CI remains pending; the old-base far/light shadow
integration command was stopped before the base move and has no claimed result.


## Every generated entry checked in actual Edge

This audit follows source `6aa6b9eb78b94c0add6d8d5acea9ea6473ec22b82c9e02e55be9d4c725979d8e`
with the WGSL-only card, paint-gradient and liquid helper-IO fixes. The
[entry-by-entry data](webgpu-edge-audit.json) accounts for all 274 registry
entries, with exact keys and outcomes. Edge 159 enables the same optional
features and limits as the game host: eight storage textures and buffers per
shader stage and 128 colour bytes per sample on the measured adapter.

235 entries translate with pinned Slang. Edge accepts 231 shader modules and
113 implicit-layout compute pipelines. All 66 complete pipeline states pass:
49 captured from the unchanged 3D starter and 17 taken from the shared card,
paint and liquid factories. These are module/layout and pipeline proofs; they
do not replace each effect's image comparison. The earlier native Naga audit
alone did not establish browser validity.

| Package | Registry entries | Slang translates | Edge modules accepted | Compute pipelines accepted |
|---|---:|---:|---:|---:|
| `air` | 21 | 21 | 21 | 19 |
| `air_check` | 5 | 5 | 5 | 0 |
| `far_check` | 1 | 1 | 1 | 1 |
| `first_light` | 5 | 4 | 4 | 0 |
| `gallery` | 4 | 4 | 4 | 1 |
| `gpu` | 1 | 1 | 1 | 0 |
| `gpu_check` | 10 | 9 | 9 | 3 |
| `ground` | 5 | 5 | 5 | 0 |
| `lens` | 19 | 19 | 19 | 11 |
| `light` | 32 | 32 | 32 | 21 |
| `light2` | 13 | 13 | 13 | 10 |
| `light_check` | 4 | 3 | 3 | 2 |
| `liquid` | 13 | 13 | 13 | 8 |
| `paths` | 3 | 1 | 1 | 0 |
| `platform` | 2 | 2 | 2 | 0 |
| `rays` | 4 | 4 | 4 | 3 |
| `rays_check` | 3 | 0 | 0 | 0 |
| `render` | 35 | 35 | 35 | 2 |
| `screen` | 2 | 2 | 2 | 0 |
| `vfx` | 54 | 35 | 33 | 25 |
| `vfx_check` | 10 | 7 | 7 | 0 |
| `vgeo` | 23 | 15 | 13 | 6 |
| `vgeo_check` | 5 | 4 | 4 | 1 |

The card family originally failed three fragment modules because implicit
texture derivatives sat in a varying shape branch. Its WGSL path computes
clamped-coordinate derivatives first and passes them to `SampleGrad`. The three
paint fragment entries likewise take UV derivatives before outline, dissolve,
wave and mask branches, forwarding that footprint through their helpers. Two
liquid shadow vertex modules failed because Slang put duplicate locations on
an internal helper struct; WGSL now separates that data from entry-point IO.
All 96 native DXIL/SPIR-V payload strings across render and liquid are
byte-identical. Restoring original card, paint-mask or liquid-shadow WGSL makes
the actual Edge test fail; all changed source is restored after each control.
The two changed package suites pass 178 tests.

### Explicitly native-only shader paths

These entries are not browser support claims. Every remaining Edge refusal is
listed here; all compiler refusals also have their exact key in the data above.
The audit exits unsuccessfully for a new unclassified refusal.

| Entries | Browser gap and porting cost |
|---|---|
| `vfx.quad_fs`, `vfx.quad_weighted_fs` | Derivatives remain inside varying drawing control flow. Full GPU VFX is already native-only because its simulation also has untranslated arithmetic/atomic paths. A complete port needs a uniform sampling footprint and a proven simulation replacement. |
| `vgeo.pyramid_first_cs`, `vgeo.pyramid_next_cs` | Workgroup barriers sit in lane-dependent loops. Virtual geometry stays native-only until the reduction work is structured uniformly and compared on real scenes. |
| `vgeo.colors_cs`, `vgeo_check.light_cs` | RGBA8 read-write storage textures are unavailable at this browser interface. A port needs separate input/output storage or a supported representation, with binding and image proof. |

39 entries are refused by Slang before browser validation. Precise arithmetic
that the WGSL target cannot preserve, unavailable arithmetic/atomic operations,
and read-write storage formats remain named gaps. No relaxed arithmetic flag
or disabled uniformity validation is used. The complete native-only key list is:

- `first_light.sparks_cs`.
- `gpu_check.probe_atomics`.
- `light_check.spark_cs`.
- `paths.over_cs`, `paths.paths_cs`.
- `rays_check.look_cs`, `rays_check.mirrors_cs`, `rays_check.probe_cs`.
- `vfx.want_cs`, `vfx.share_cs`, `vfx.thin_cs`, `vfx.move_cs`, `vfx.drop_cs`, `vfx.count_cs`, `vfx.bear_cs`, `vfx.keep_cs`, `vfx.join_cs`, `vfx.arrive_cs`, `vfx.size_up_cs`, `vfx.dress_cs`, `vfx.editor_reset_cs`, `vfx.merge_lamps_cs`, `vfx.collect_puffs_cs`, `vfx.count_box_cs`, `vfx.list_puffs_cs`, `vfx.quad_vs`, `vfx.solids_cs`.
- `vfx_check.detail_mean_cs`, `vfx_check.outline_error_cs`, `vfx_check.weigh_cs`.
- `vgeo.pick_cs`, `vgeo.pick_bent_cs`, `vgeo.resolve_cs`, `vgeo.resolve_bent_cs`, `vgeo.shown_cs`, `vgeo.sort_cs`, `vgeo.views_cs`, `vgeo.walk_cs`.
- `vgeo_check.small_cs`.

The recommendation remains **adopt for some platforms and effects**: browser
2D and the validated core 3D/light/film paths, with native WebGPU as an explicit
backend choice. Keep Direct3D 12/Vulkan for full GPU VFX, virtual geometry,
hardware rays and the other recorded feature gaps. The progressive full-light
comparison below now covers visible gameplay as well as loading-state replay.

## Visible full light after progressive startup

PASS on source `a22c699e61b95bb9e11a797fa7789bedf2f3253e8bdd003317c39d4063bf871e`,
based on `c1aa765cbc8fa1f5239f06d1b72936af2832f8363a677b0e24869d30e23ddd0c`.
The [structured result](webgpu-progressive.json) records all six pictures.

The unmodified 3D starter uses its default quality and temporal jitter. A private
instrumented engine records each browser frame's actual incoming `Arriving`,
raw input, resize/density and accepted pipeline-cache entries. The native
Direct3D 12 reference replays the same attempted frames and successful frames,
with the same rendering layers and supported sample counts. Inventory names
must match; no missing pipeline is compiled implicitly during replay.

The probe enters Play through the actual menu, checks that gameplay is unpaused,
then leaves 20 gameplay frames for the title to clear before capturing six
complete 480 by 270 pictures. In this run the checkpoints are frames 201, 202,
203, 208, 216 and 232, covering game ticks 21 through 52. All six raw world/clock
strings match exactly, including floating-point spellings and large integers.
All six pictures have zero pixels over six channel levels, with maximum
difference one. The existing limit remains at most one pixel in a thousand
over six. No filtering, quality change or jitter override is used.

An initial plan-only full-light check captured the opaque title/loading page.
Its exact image matches were insufficient evidence: removing full light still
passed. The corrected probe requires visible gameplay. Removing Later/full-light
preparation now fails its first picture with 29,463 of 129,600 pixels over six
and maximum difference 22, while raw game state still matches. Dropping recorded
picture progress instead fails raw-state equality on the first checkpoint,
including a one-tick simulation difference. Both controls use the same recorded
browser run.

This is one functional run with six picture/state samples, not a startup timing
measurement. Its first complete submitted renderer frame is 29, which still may
be behind a menu; its first captured visible full-light frame is 201. Existing
native Windows/Linux picture results and the separately repeated startup timing
results retain their own scope. This run does not establish parity for every
optional effect, browser or graphics adapter. Full CI remains pending.
