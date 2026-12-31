# WebGPU fit and 2D experiment

Base: ef1ed50cd1a7b4887757f1ad8031dcdeaac70bffb2dff39d791804300e699cc1.
2D has now been drawn and compared. The mapping below distinguishes the implemented portable path from remaining work.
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
