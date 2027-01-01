PASS: warm baseline and pinned-source audit; fresh-program controls and frame-one attribution follow separately.

# First use on the default SDL/Direct3D 12 backend

This investigation keeps the desktop default and rendering quality unchanged.
It asks where the owner thread blocks on actual programs, before choosing a
remedy. The measurement fixture is `tools/platform/first-use.blood.in`, based
on integration `a56387f8c8526ed7d9369b4a7dd4bfede0d5d40e7f2a49064461e447c87b5f8b`.
It changes no production backend policy. Builds and functional checks precede
the coordinated CPU-quiet interval; their timing is excluded.

## The SDL threading question

There is **no portable documented permission established for concurrent shader
and graphics/compute pipeline creation** in the pinned SDL 3.4.22 API. The
official creation documentation and the release header do not give those calls
a thread-safety statement. The overview documents parallel command buffers,
and the command-buffer documentation explicitly confines each buffer to the
thread that acquired it. Those statements concern command recording, not an
automatic promise for every device call.

Sources were independently fetched from the official `release-3.4.22` tag.
`SDL_version.h` says major 3, minor 4, micro 22. These are SHA-256 values:

| Source | SHA-256 |
|---|---|
| `include/SDL3/SDL_gpu.h` | `126b7407f5a81448a8888e435dee49a1c1c9808e6c3f4eb93a91778066b8c3e5` |
| `src/gpu/SDL_gpu.c` | `5560ff468bdb8b81ffe7ea52cc155c799f6c7b403ea12939024c9d1704f41e6f` |
| `src/gpu/d3d12/SDL_gpu_d3d12.c` | `567885ba50ef208feb03166a4fac0fa41f40386f5f64ec201034ce9366233a5e` |
| `include/SDL3/SDL_version.h` | `57699fa4dbf6bb1baccdca06b7349968275750180549652c244f954d12d003ac` |

The [pinned common source](https://github.com/libsdl-org/SDL/blob/release-3.4.22/src/gpu/SDL_gpu.c#L963)
checks the device and creation inputs, then dispatches to the backend. It has
no main-thread assertion in these three creation functions and no creation
lock surrounding them. That alone is not a public concurrency contract.

The [pinned Direct3D source](https://github.com/libsdl-org/SDL/blob/release-3.4.22/src/gpu/d3d12/SDL_gpu_d3d12.c#L2965)
creates compute root signatures and PSOs from local inputs; graphics creation
begins at line 3205 and calls `ID3D12Device_CreateGraphicsPipelineState` at 3288.
Its descriptors, root-signature storage and new pipeline object are local to
the call. Shader creation copies precompiled DXIL rather than compiling Slang
or HLSL. The creation path reads the live renderer's device and configuration.
There is no SDL-owned persistent PSO blob supplied: both compute and graphics
descriptors have an empty `CachedPSO`. Retaining the driver's own disk cache
is a different matter.

Shared staging descriptor pools have their own mutex; they are used for
resource descriptors and do not establish the creation API's general contract.
Pipeline references use atomics. Deferred graphics/compute release takes the
renderer disposal lock. Shader release immediately frees its bytecode and
object, so a future worker must own the shaders until pipeline creation returns.
No device or inputs may close while a worker is inside creation. Queue
cancellation, publication and joining before device destruction would still
belong to the owner.

The pinned [error header](https://github.com/libsdl-org/SDL/blob/release-3.4.22/include/SDL3/SDL_error.h#L125)
does explicitly document thread-local errors. A worker would have to copy an
error on that worker before another SDL call changes it; the owner cannot read
the worker's message with its own `SDL_GetError`. The engine's FFI and mutable
driver wrappers would also need an audited worker boundary. No concurrent SDL
creation trial is used as a substitute for these missing API guarantees.

The official reference pages inspected are
[graphics creation](https://wiki.libsdl.org/SDL3/SDL_CreateGPUGraphicsPipeline),
[compute creation](https://wiki.libsdl.org/SDL3/SDL_CreateGPUComputePipeline),
[shader creation](https://wiki.libsdl.org/SDL3/SDL_CreateGPUShader), and the
[GPU overview](https://wiki.libsdl.org/SDL3/CategoryGPU). Contemporary wiki pages
are checked separately from the independently pinned source. A default portable
SDL worker therefore remains outside the recommendation for this experiment.

## Measurements

Accepted measurements use three fresh optimized processes per scenario,
with retained warm driver disk caches. Ordinary 2D Swarm is the control. The
3D starter and Harbour keep their actual update, loading/title, input and asset
paths; the probe enters Play through the menu. The thirteen spatial library
effects run through scenery and the three flat effects through CPU drawing,
with normal effect budgets. Rendering stays at default quality and jitter.

Creation timing surrounds the complete driver call, including SDL shader
objects, input construction, root signatures and PSO creation. It records
names, fixed-state variants, frame and loading/play/effect phase. Frame work
also includes simulation, engine cache work, other resource creation, upload
and any waits during drawing. These are outside the creation-call timer; a
slow frame is not automatically attributed entirely to its programs. Frame work
starts after host pacing and ends after presentation; raw intervals between
submitted frames retain pacing too. The hidden real-time host uses dummy audio.
These are owner-thread and hidden-submission measurements, not compositor or
physical input-latency measurements. The combined fixture executable contains
all worlds, so its whole-process launch cost is not the size or launch cost of
a separately packed ordinary 2D game.

## Warm baseline result

Measured source: `84dd9eab56cb3ba623020ec0c413f185d49cc0c89bc568c92ff25bab4526e843`,
base `a56387f8c8526ed7d9369b4a7dd4bfede0d5d40e7f2a49064461e447c87b5f8b`.
The [complete JSON](sdl-first-use.json) retains three samples of every case;
the [program CSV](sdl-first-use.csv) names every graphics/compute specification
with its median, minimum and maximum milliseconds. All 141 rows have three
samples. There are 423 successful creation calls and 8,640 frames in total.

Each shared card turn launches five fresh processes. Rounds one and three use
starter, Harbour, spatial FX, flat FX, ordinary 2D; round two reverses that order.
The vendor driver disk cache is retained and warm. No cache was cleared or
disabled. The starting five-second CPU sample is 6.789 percent mean, 11.429
maximum. The interval was released immediately after the third turn, before
analysis. A subsequent sample is 11.088 mean, 14.919 maximum; that ending sample
was taken after release and is retained as context, not a reservation.

At 60 Hz one frame is 16.667 ms. The table gives medians across the three
processes, except the last column, which is the three-run largest single call.

| Scenario | Unique specifications | All creation ms | Worst frame work ms | Largest individual call ms |
|---|---:|---:|---:|---:|
| 3D starter | 42 | 27.576 | 99.770 | 1.589 |
| Harbour | 29 | 18.166 | 53.122 | 1.614 |
| Spatial library FX | 68 | 38.132 | 85.666 | 1.966 |
| Flat library FX | 1 | 0.882 | 1.871 | 1.124 |
| Ordinary 2D Swarm | 1 | 1.189 | 3.958 | 1.291 |

Every spatial run has exactly one frame over 16.667 ms: frame one. The starter
and Harbour call it Loading; FX calls it effects opening. All later game/effect
frames are below that work threshold in these runs. The flat cases have zero
late frames. Their single pipeline is the opening `flat_vs/flat_fs`. Each
spatial case creates that opening pipeline at frame zero and all remaining
programs at frame one. Thus this baseline has already initialized the spatial
FX bank before its first particles appear; a delayed first scenery loan is
needed to test genuinely late bank initialization.

The frame-one creation batches have median sums 26.358 ms for the starter,
16.940 for Harbour and 36.732 for spatial FX. The corresponding measured time
outside those call intervals is 73.412, 37.864 and 48.935 ms. This arithmetic
remainder is not an allocation or GPU-wait attribution, nor a prediction that
removing a call preserves all other timing. Pipeline scheduling alone does
not explain the entire first-frame stall.

All default pictures, quality and jitter remain unchanged. The ordinary 2D
route has no production policy change. These warm observations do not establish
first-install behavior, every optional setting, displayed cadence or a packed
2D executable's launch cost. The next comparison needs genuinely new shader
bodies and a breakdown of the remainder before selecting a remedy.
