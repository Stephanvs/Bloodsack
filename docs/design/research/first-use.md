# First-use rendering freezes

Status: measured, with a proposed repair. No general preparation or disk-cache repair is implemented here. Smoke belongs to its separate repair.

The engine can stop for more than a second when a feature first appears. In the repeated matrix the first SDL Vulkan sprite took 1,634.779 ms, of which 1,618.304 ms was inside pipeline creation calls. Its warmed frames took 0.785 ms. Fresh pipeline objects alone do not reproduce the worst stop once the vendor's private code cache is warm: the median of three fresh-device sprite runs was 25.132 ms. Both numbers matter.

Measured source: `72c5ea880681f119093884cde727addfc1307a73a13f9e3e9434c7b52f690d62`, based on `55db57718dbf0ca8817900b17c2e1f255c04d38577a365f79bdcef08a2713d89`. The measurements change no engine code. The later report and summarizer do not change the measured executable.

## Method

`examples/first_use` opens a fresh device and renderer for each case, registers procedural assets, draws sixty baseline frames, introduces one feature in frame 60, and draws thirty following frames. The small scene has solid models, a ground, sky and sun. Output is 640 by 360; the resize cases change it to 960 by 540. The window case presents to a hidden window with vsync off. The other cases render offscreen. Each frame waits for the previous work before its clock begins, then measures from CPU recording through submit and GPU completion. These are elapsed frame intervals, not GPU timestamp durations or a paced 60 Hz session.

The baseline median uses frames 30 through 59; the warmed median uses frames 61 through 90. The table takes the median of each of those measurements over three runs. It also retains the first feature frame, CPU recording time, pipeline creation time, largest later frame, and later pipeline events. Setup through the first baseline frame is measured separately; it excludes device opening. Pipeline counts cover all sixty startup frames.

There are 43 cases on SDL Direct3D 12, SDL Vulkan and native Vulkan, repeated three times: 387 case measurements and 35,217 frames. Each group rotates backend order between rounds: D3D12/Vulkan/native, Vulkan/native/D3D12, native/D3D12/Vulkan. Groups run in order core, lens, other, VFX. Case order is fixed within a group. All timed runs used the shared GPU scheduler on one RTX 3090. The private vendor cache is retained across cases and runs. Initial observations therefore depend on what earlier work compiled; this is not a cache-cleared or cross-vendor comparison.

`Count` delegates the complete GPU driver API and times graphics and compute creation calls. `render.Engine` is provided above it: a wrapper above an already captured renderer driver misses those calls. Counts are driver API requests; a backend can create several native objects for one request, including the native Vulkan compute variant for hardware rays. The CSV includes all 129 feature/backend aggregates, baseline and warmed times, first-frame range, startup costs, delayed events and creation durations. It contains no local paths or raw logs.

## Largest first observations

These are observed maxima from the three-run matrix, worst first. The creation column is the duration in creation calls in that same frame. They are evidence of cache sensitivity, not repeated medians or guaranteed upper bounds.

| Feature | Backend | First frame ms | Pipeline creation ms |
|---|---|---:|---:|
| VFX sprite | SDL Vulkan | 1,634.779 | 1,618.304 |
| Tracing | SDL Vulkan | 863.493 | 857.322 |
| Multisampling | SDL Vulkan | 749.261 | 734.180 |
| Lens layer activation | SDL Vulkan | 685.140 | 671.360 |
| Tracing | Native Vulkan | 636.011 | 630.577 |
| Glass | SDL Vulkan | 421.798 | 420.589 |
| Water | SDL Vulkan | 343.346 | 336.023 |
| 2D bounce | SDL Vulkan | 196.519 | 194.189 |
| 2D lamp | SDL Vulkan | 181.027 | 178.666 |
| Edge filter | SDL Vulkan | 172.533 | 160.149 |

An earlier D3D12 pilot observed sprite 1,398.352 ms / creation 1,374.540 ms, tracing 702.299 / 682.904, multisampling 507.736 / 489.440, lens activation 398.314 / 375.192, water 310.132 / 295.570, 2D bounce 200.695 / 188.165, 2D lamp 164.380 / 158.159 and menu 87.355 / 78.268. These separate pilot observations are not mixed into the repeated matrix. The later D3D12 matrix benefits from that earlier driver compilation.

## Repeated results

Each cell is **first feature frame / warmed frame**, in milliseconds, median of three runs. Rows are ranked by the largest backend median of the first frame. New pipelines includes delayed creations; the far caster's four are all in frame 61, not frame 60. Counts agree across backends and all three repetitions.

| Feature | SDL D3D12 | SDL Vulkan | Native Vulkan | New pipelines |
|---|---:|---:|---:|---:|
| dynamic-on | 69.748 / 2.377 | 37.849 / 2.274 | 29.017 / 2.084 | 33 |
| vfx-flipbook | 44.980 / 0.923 | 21.673 / 0.831 | 19.579 / 0.633 | 36 |
| vfx-model | 39.283 / 0.867 | 25.177 / 0.851 | 20.445 / 0.628 | 38 |
| vfx-sprite | 37.715 / 0.864 | 25.132 / 0.785 | 23.201 / 0.661 | 36 |
| vfx-ribbon | 36.804 / 0.833 | 23.395 / 0.831 | 19.122 / 0.631 | 36 |
| vfx-streak | 36.565 / 0.846 | 23.102 / 0.835 | 19.528 / 0.640 | 36 |
| vfx-light | 35.514 / 0.804 | 22.976 / 0.826 | 19.479 / 0.600 | 36 |
| vfx-scene | 35.442 / 0.829 | 24.868 / 0.866 | 19.878 / 0.664 | 37 |
| vfx-lying | 35.268 / 0.848 | 22.369 / 0.795 | 19.752 / 0.634 | 36 |
| vfx-hidden | 33.536 / 0.776 | 21.583 / 0.800 | 22.954 / 0.674 | 36 |
| vfx-pixel | 33.498 / 0.823 | 20.779 / 0.820 | 20.024 / 0.624 | 36 |
| vfx-trail | 33.346 / 0.848 | 21.959 / 0.824 | 19.972 / 0.693 | 36 |
| lens-on | 29.419 / 1.022 | 16.394 / 0.771 | 8.954 / 0.529 | 12 |
| lens-glow | 29.311 / 0.810 | 13.517 / 0.636 | 5.245 / 0.416 | 2 |
| lens-reflections | 29.284 / 0.877 | 11.466 / 0.534 | 6.257 / 0.410 | 3 |
| lens-filter | 29.163 / 0.793 | 11.123 / 0.537 | 5.512 / 0.412 | 3 |
| lens-motion | 27.433 / 0.775 | 10.893 / 0.518 | 5.370 / 0.409 | 2 |
| lens-focus | 25.294 / 0.852 | 10.909 / 0.541 | 5.445 / 0.427 | 2 |
| lens-table | 23.034 / 0.683 | 13.102 / 0.669 | 5.079 / 0.350 | 0 |
| lens-multisample | 19.756 / 0.617 | 14.621 / 0.481 | 8.038 / 0.461 | 9 |
| paths | 18.877 / 0.917 | 10.928 / 1.082 | 11.330 / 0.979 | 8 |
| water | 17.895 / 0.586 | 9.704 / 0.505 | 6.370 / 0.391 | 9 |
| flat-bounce | 14.025 / 0.979 | 4.407 / 0.910 | 3.169 / 0.713 | 8 |
| window-resize | 13.885 / 0.528 | 7.305 / 0.370 | 6.275 / 0.476 | 0 |
| flat-lamp | 9.851 / 0.309 | 6.417 / 0.323 | 2.511 / 0.218 | 7 |
| resize | 8.965 / 0.405 | 5.602 / 0.359 | 4.295 / 0.270 | 0 |
| menu | 7.415 / 0.395 | 6.191 / 0.362 | 5.122 / 0.274 | 1 |
| captions | 6.899 / 0.387 | 4.428 / 0.344 | 3.876 / 0.281 | 1 |
| lens-super | 6.133 / 0.605 | 3.950 / 0.546 | 1.020 / 0.433 | 0 |
| lens-balanced | 5.096 / 0.563 | 1.330 / 0.594 | 0.997 / 0.437 | 0 |
| glass | 4.733 / 0.439 | 2.805 / 0.365 | 2.384 / 0.292 | 12 |
| fade | 4.622 / 0.450 | 2.337 / 0.352 | 2.135 / 0.287 | 12 |
| shadow-lamp | 4.165 / 2.523 | 3.183 / 2.343 | 2.597 / 2.158 | 7 |
| lens-grade | 1.027 / 0.607 | 0.507 / 0.499 | 0.355 / 0.383 | 0 |
| lens-adapt | 0.748 / 0.683 | 0.447 / 0.437 | 0.394 / 0.392 | 0 |
| lens-grain | 0.736 / 0.707 | 0.460 / 0.491 | 0.365 / 0.343 | 0 |
| lens-vignette | 0.694 / 0.702 | 0.488 / 0.463 | 0.355 / 0.360 | 0 |
| lens-temporal | 0.601 / 0.677 | 0.623 / 0.539 | 0.380 / 0.427 | 0 |
| cut-out | 0.594 / 0.416 | 0.342 / 0.362 | 0.302 / 0.270 | 0 |
| lens-sharp | 0.586 / 0.572 | 0.487 / 0.491 | 0.439 / 0.435 | 0 |
| lens-fringe | 0.547 / 0.567 | 0.449 / 0.473 | 0.450 / 0.408 | 0 |
| bent | 0.517 / 0.436 | 0.348 / 0.357 | 0.305 / 0.281 | 0 |
| far-caster | 0.387 / 0.389 | 0.333 / 0.362 | 0.252 / 0.275 | 4 |

The far-caster event in frame 61 has median total times of 2.680 / 3.555 / 1.452 ms, with 0.218 / 0.070 / 0.065 ms in creation calls, in D3D12 / SDL Vulkan / native order. Its initial texture/allocation work matters more than those already familiar depth shaders. A test that examines only frame 60 misses this work.

Bent and cut-out models make no new pipelines because the baseline prepares their ordinary solid and shadow variants. Glass and fading share a pack of twelve. Grain, fringe, vignette, grading, adaptation and sharpening change existing shader inputs. Temporal antialiasing shares a pipeline already prepared by the lens layer. They do not all need a separate compiled variant.

VFX makes its common simulation and painter pack on construction even for a hidden effect. Model particles add two calls; scene collision adds one. These cases use the public VFX API with an Rgba16Float intermediate and copies before and after the effect. Those copies are present during baseline too. The solid model case includes its first tiny mesh upload. Particle-light makes a VFX lamp list; it does not activate another dynamic-light layer. Volume and fog-grid smoke are excluded.

The menu is a real `screen.Screen` UI. Captions exercise the public `screen.Painter` game-image/text compositor used by the desktop host, without audio or the host's private caption-history logic. Water and tracing use their real rendering layers. Dynamic activation provides `light.Dynamic` after the sixty baseline frames; the shadow-lamp case already provides that layer, then introduces the lamp. The colour-table case includes the real upload and grading work.

## What an unused provided layer costs now

The following are existing startup costs, before a new preparation system. Cells are **setup plus first frame / baseline frame** in milliseconds, median of three. All ordinary 3D rows start from the same scene. Device opening is excluded. Each row has its own fresh runs; these are not paired incremental-cost estimates. In particular a warm vendor cache and scheduling differences can make a row faster than the plain scene.

| Present at startup, feature unused | SDL D3D12 | SDL Vulkan | Native Vulkan | Startup pipelines |
|---|---:|---:|---:|---:|
| Ordinary 3D, no optional rendering layer | 43.680 / 0.389 | 39.069 / 0.333 | 26.306 / 0.266 | 18 |
| Dynamic light, no added lamp | 123.968 / 2.482 | 47.102 / 2.314 | 51.922 / 2.054 | 51 |
| Lens, plain look and antialiasing off | 67.409 / 0.601 | 26.157 / 0.583 | 21.702 / 0.365 | 24 |
| Liquid, no pool | 39.581 / 0.412 | 24.419 / 0.332 | 23.819 / 0.258 | 18 |
| Screen, empty menu | 37.628 / 0.388 | 22.144 / 0.344 | 18.589 / 0.257 | 18 |
| Paths, tracing off | 38.293 / 0.419 | 21.354 / 0.366 | 18.710 / 0.258 | 18 |
| 2D light, no lamp, separate flat scene | 22.900 / 0.164 | 14.335 / 0.136 | 11.604 / 0.106 | 1 |

Dynamic lighting already pays for 33 more startup calls with no added lamp, and has substantial steady work in this scene. Preparation alone does not remove that existing cost. Unused liquid, screen and tracing layers make no extra pipeline requests in their baseline. VFX is constructed at first use in this audit, so the table does not claim a measured startup cost for an unused scenery layer.

The cost of a complete proposed inventory is still unmeasured. Its union is not the sum of this table: different features share shaders and full pipeline specifications. The large first observations show how much work can move into loading, but do not predict the exact new loading time or pipeline memory.

## Proposed automatic repair

Start with preparation during loading for the layers actually provided by a game. It covers the normal static layer stack on all three backends, keeps the eventual picture unchanged, and needs no new game setting or registration list. Do not start by compiling every package in the engine.

1. Give rendering layers a chained preparation hook alongside `Passes.list` and `Passes.run`. The terminal layer does nothing. Each active layer declares its finite pipeline families, including supported sample counts, output/depth formats, winding, culling, and the optional modes a player can enable. The standard renderer includes glass/fade, far maps, mirrored and bent/cut variants. Scenery delegates to the VFX factories; the desktop prepares its menu and caption painters too. A layer absent from the stack contributes no inventory.
2. Share specification factories and cache keys between preparation and drawing. Do not copy shader/specification lists into a second place. Preparation fills the caches later draw calls read. VFX pipelines need an owner separate from particle buffers: preparing and discarding a temporary `Vfx` would throw away the benefit. Share them for the device lifetime with explicit release ownership; buffers, trails and textures can still be allocated when needed. Never reuse a pipeline from another device.
3. Have the host start this automatically after device creation, before play, while its loading page is shown. Process a bounded number of pipeline requests per loading turn and pump host events between calls. One driver call can still be long, so this first version does not promise a smoothly animated loading page. Preparation must not advance the game, consume loans, change camera history, or simulate fake frames. Offscreen renderers need the same automatic path before their first playable picture. Device recovery repeats preparation.
4. Separate other first-use work from compilation. Resize, colour-table changes, supersampling and balanced resolution made no new pipelines here. Dynamic activation's median D3D12 frame is 69.748 ms but only 16.285 ms is in pipeline creation; VFX sprite is 37.715 / 15.340 ms after driver caching. Retain the resource upload budget, prepare common fixed tables, and stage size-dependent allocations where safe. Resize must keep presenting the previous complete picture until new resources are ready. Measure allocation and upload separately before claiming these stops are fixed.
5. Add per-layer `gpu.Sim` regression tests: prepare, render sixty baseline frames, introduce each mode, then assert zero graphics and compute creations through the following thirty frames. Include the delayed far-map frame, a cut, four views, mirrored/cut/bent/glass materials, player antialiasing changes, resize and device recovery. Record pipeline counts immediately after preparation. Deliberately omit one prepared family and prove the test fails. Real-driver repeats remain necessary because allocation or backend compilation deferred until submission is invisible to a count-only test.

The audit's dynamic-on case deliberately introduces a provider after startup. A startup inventory cannot know a layer that is not yet present. A newly appearing layer must enter an automatic loading transition or use a prepared fallback while its inventory becomes ready. Custom runtime shaders, new formats and manually constructed low-level VFX objects have the same limit. The repair must state its scope honestly; a custom pass cannot obtain automatic preparation merely by making its first pipeline call in play.

An asynchronous second stage can prepare on a worker and keep the last valid effect or a specified simpler image until the whole replacement is ready. This needs explicit device/thread ownership and synchronized publication; current frame caches and native Vulkan scratch/card mutation cannot simply be used concurrently. A shadow, traced picture and transparent material each need a coherent fallback, not an arbitrary skipped draw. Build this only after the loading path and its tests establish the inventories. Measure loading duration, memory, first-use excess and unused-layer cost before and after on the same backend order.

A native Vulkan disk cache is a useful addition for repeat runs. `engine/vulkan/pipelines.blood` currently passes cache handle 0 to both graphics and compute creation, so the engine supplies no persistent Vulkan pipeline cache. Create and load one per compatible device/driver, validate the standard cache identity, tolerate missing or stale files, save atomically to the host cache location, and fall back to empty on failure. Serialize access to the cache. It cannot cure SDL backends, the first run, resource allocation, or a pipeline that was never prepared. It is not a substitute for the automatic loading path.

Suggested first implementation: preparation contract and shared factories for the standard renderer plus one optional layer, host loading integration, and the failing-when-omitted Sim tests. Measure its complete startup inventory before expanding it. General pipeline caching, asynchronous effects and disk persistence remain proposals here.

## Reproduce and checks

Build `blood build first_use.main -o .scratch/first_use.exe`. Run `python examples/first_use/measure.py .scratch/first_use.exe GROUP --rounds 3` for core, lens, other and VFX, under the GPU scheduler when sharing a card. See the example README for individual cases. Run the summarizer with the four `GROUP-all.json` files and `--csv`, `--table`, optionally `--chart`; it needs only Python's standard library.

Both focused audit tests pass. Disabling graphics counting on purpose makes the counter test fail, and restoring it passes. The glass test verifies the first feature frame makes pipelines and the following thirty reuse them. All 43 cases complete on all three backends in all three rounds. Full repository verification is pending CI. This work adds a measurement example and research results; it does not repair engine freezes yet.

The CSV is [first-use.csv](first-use.csv). Complete raw JSON records stay in scratch, outside the committed report. Absolute costs are specific to this scene, resolution, device, software and cache history. Peak scheduling delays, cache-cleared behaviour, other cards and the full host caption-history path are not established by this audit.
