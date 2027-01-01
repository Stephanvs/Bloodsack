# Pipeline preparation

Preparation and drawing use one complete-specification device cache. A rendering layer contributes through `render.Prepares`, independently of its drawing passes. Existing custom drawing layers need no new method. A tool can prepare its provided inventory with `Renderer.prepare`; hosts use `Renderer.preparation_for(scene)` to order it for the first picture.

Browser preparation is automatic. Native desktop preparation is experimental and off by default: `DesktopOptions { prepare_pipelines: true }` enables the worker. With it, native Vulkan compiles immutable C inputs on a persistent worker. Input construction, publication, validation, cancellation and device closure remain on the owner thread. Inputs are constructed in portions of at most eight milliseconds, apart from an indivisible driver call; Later inputs wait until First is ready. A drawing request after First supersedes a queued request or joins only its exact in-flight compilation. It never waits for the remaining inventory. Disabled modes are Last. Exact runs keep on-demand compilation.

SDL desktop keeps on-demand compilation. The trial policy that compiled its entire inventory in owner-thread portions made the first picture substantially slower: one cold 3D starter observation rose from 2,442 to 6,981 ms on D3D12. Eight-millisecond portions cannot bound an individual driver call. The native worker and browser async protocol remain enabled; this report makes no claim that SDL compilation became asynchronous.

An asset-free title counts First only. A loading page with named assets also counts Later. Unused flat lighting and bounce are Last; darkness, lamps or bounce in the first scene promote the relevant specifications to First. First completion releases drawing even while Later and Last remain. The complete default native inventory contains 23 flat or 165 spatial specifications, including disabled settings and supported multisample variants. Preparing every specification therefore has a measurable memory cost.

## SDL source inspection

The engine pins SDL 3.4.22 in `engine/platform/vendor/sdl3/SOURCE.md`. This inspection used the local source copies supplied by the earlier black-picture investigation, whose report identifies them as 3.4.22. The tag was not independently verified against a downloaded source archive in this task. SHA-256: D3D12 `567885ba50ef208feb03166a4fac0fa41f40386f5f64ec201034ce9366233a5e`; Vulkan `bba38d665004c052b7d445865cb8dec756115b733c1efa773c4d373223ad3ff3`.

In `src/gpu/d3d12/SDL_gpu_d3d12.c`, compute creation starts at line 2965 and graphics creation at 3205. Each builds a separate root signature and pipeline object. The graphics PSO device call is at 3288. The staging descriptor pool locks allocation and expansion at 3186 through 3200; other descriptor-pool accesses also have pool locks. Pipeline references use atomics. Deferred destruction uses the renderer's disposal lock. There is no single global creation lock around those two creation functions, and no shared PSO cache in them.

In `src/gpu/vulkan/SDL_gpu_vulkan.c`, descriptor-set layout lookup locks at 3865, graphics pipeline layout lookup at 4001, and compute pipeline layout lookup at 4121. Graphics creation starts at 6333 and compute creation at 6687. Graphics creation uses a separate transient render pass and passes a null pipeline cache to `vkCreateGraphicsPipelines` at 6618; the source explicitly leaves pipeline caching as a TODO. These locks are evidence about particular shared tables. They do not establish a public thread-safety guarantee for every reachable operation, device loss or simultaneous disposal.

No SDL worker use follows from this inspection. The upstream question is whether shader and graphics/compute pipeline creation on an existing device is supported concurrently with rendering, including properties, error handling, device loss and release, and which caller lifetime requirements apply.

## Measurement method

Each sample is a fresh process that opens two complete game/device sessions, each running 600 paced hidden frames with dummy audio. The first is called cold process/objects; the second has warmed native libraries. Vendor disk caches are retained. This is not a cache-cleared driver comparison. Before and after use byte-identical game programs and assets. GPU time is scheduled one process pair per shared turn, allowing other workers between turns. No compiler job runs alongside these measurements.

The host reports elapsed time from opening to its first complete game submission, worst game/CPU work through submission during the first ten seconds, and longest interval between complete game submissions in that interval. Hidden submissions do not measure compositor visibility. A zero interval when the first picture arrives after ten seconds means no comparable interval was observed. Process private and working memory are sampled every five milliseconds. Driver-owned pipeline VRAM is not separately observable through this measurement.

## Native gate and resulting default

The three native 3D starter process pairs did not meet the coordinator's gate. Medians in milliseconds:

| Load | Before first / worst / gap | Prepared first / worst / gap |
|---|---:|---:|
| Cold process | 749.518 / 35.961 / 37.987 | 839.994 / 52.134 / 48.387 |
| Warm session | 439.312 / 25.197 / 59.628 | 469.514 / 39.832 / 29.577 |

These measure preparation commit `96158b5214a53b27baf723135b1744fd93c774396d354b129928c59acec9ddd3` against an instrumented `59f2f971686eff9a7fe7b0507103e86cb3d7f5ca8f89da5d9b29cf74d6df01d5` baseline; its rendering sources match integration base `15dfe104f68b1f9018440f1dd51c882e5da79a0acab356934b5d37a794b60b79`. Cold first-picture ranges were 711.012 to 3,035.054 ms before, and 533.984 to 3,181.110 ms prepared. Warm ranges were 389.081 to 566.684 ms before and 422.352 to 498.606 ms prepared. A warm gap improvement alone does not pass the gate. [The CSV](pipeline-preparation.csv) also gives working/private memory and all three-run ranges.

Accordingly, native preparation is opt-in and SDL remains on demand. No native performance improvement is claimed. Optional inventories and disk caching remain later work.

These experimental timing numbers started before SDL initialization. A subsequent delay-load fix moves the host clock read behind `platform.start`: reading SDL's clock before loading SDL crashed a standalone real-card recovery test. Current host first-picture measurements exclude SDL initialization; they must not be mixed with these earlier numbers. Whole process-pair wall time includes both initializations and both 600-frame sessions, rather than isolating first initialization.

An initial rapid-entry recording placed all Enter taps in one frame because it lacked `step` commands. Its title-only samples are excluded. The corrected recording places an Enter tap every two frames; a dump must end on Play. The `played` field is not a suitable assertion because it records persistent-game state only when `keeps` is enabled. No complete accepted three-pair rapid-entry comparison was obtained before native preparation was disabled by default.

## Lifetime regression

The random Vulkan fixture created pipelines with `Gpu.pipeline` and `Gpu.compute`, but released them with raw `Driver.drop`. Equal complete specifications now share a native handle; a raw drop bypasses the device's share count and leaves its cache pointing at a released object. The fixture now uses `Gpu.release_pipeline` and `Gpu.release_compute`. Restoring the raw drops reproduces exactly `384 of 500: seed 0, step 166: could not bind a pipeline: it was released`. With the fix, all 65 Vulkan tests pass, with one additional Linux-only case skipped on Windows. The 46 GPU tests, including last-share and duplicate-publication lifetimes, pass. No production lifetime defect was established by these failures.

## Default desktop follow-up

![Three alternating SDL warm starts](pipeline-preparation.svg)

Fresh 2D and 3D generated game sources both pass `blood check` against the refreshed engine. The final default-policy SDL comparison uses the corrected clock after SDL initialization. Three new process pairs alternate baseline and the cache fast path; each supplies one warmed-session sample. The game programs and assets are identical. These measurements exercise the default demand-only path, without an inventory or pipeline worker.

| Pair | Before first ms | Repaired first ms | Difference ms |
|---|---:|---:|---:|
| 1 | 227.237 | 122.586 | -104.651 |
| 2 | 336.243 | 286.376 | -49.867 |
| 3 | 215.011 | 359.600 | 144.589 |

The median paired difference is -49.867 ms, ranging from -104.651 to 144.589 ms. Before the empty-queue repair, the preceding three warm starts were 236.902, 234.216 and 293.631 ms before versus 249.233, 263.702 and 456.509 ms with the cache (medians 236.902 and 263.702 ms). Those consistently slower observations prompted the CPU isolation and this final repeat. Unpaired first-picture medians are 227.237 and 286.376 ms. Median worst startup work is 22.059 before and 21.392 ms repaired; the longest complete-picture interval is 30.089 before and 22.866 ms repaired. The baseline has fifteen late frames in these three warm sessions and the repaired path has zero. This does not establish a statistical speedup, but it does not repeat the preceding three pairs in which every repaired start was slower. The CSV keeps all three-run ranges and measured private/working memory.

The repaired cache path skips complete specification copies before empty failure and worker queues. The measured GPU code is `a6210897acd9eea8f5514d833ec2faf88c52deedf65a4bb2db97782f1b9e3d78`; the benchmark retains the earlier controlled starter fixture and integration sources described above, with this device fast path copied in. The latest browser and generated-effect integrations are covered by package checks, not by these controlled timing binaries.

A separate CPU-only probe uses the actual 3D starter World scene on `gpu.Sim`: three models, sixteen graphics pipelines and two computes. It times the whole `Gpu.pipeline` and `Gpu.compute` calls, including cache comparison, cloning, retained failures and in-flight lookup, with `std.perf.now_ns`. Six fresh simulated devices/renderers give median baseline 0.081 ms (range 0.062 to 0.109 ms) and repaired cache 0.464 ms. The repaired six-run range is 0.326 to 0.509 ms; a separate first pilot observed 1.430 ms. Five following snapshots add zero pipeline-call time in every sample because frame-local handles bypass this path. These sums meet the two-millisecond CPU allowance; they cannot explain a 300-millisecond host-start outlier. Default desktop drawing never searches the preparation inventory each frame.

## What native preparation still needs

Keep the worker off by default until the cold/warm first-picture and complete-picture-gap gate passes on the integrated renderer. The next experiment is persistent `VkPipelineCache` data, with driver/device pipeline-cache UUID validation, a bounded file, atomic replacement and harmless fallback when a driver rejects it. Load before worker creation and collect data only after outstanding compilation has joined; keep the existing owner-thread publication and cancellation rules. A Vulkan cache created without external-synchronization flags can use the driver's internal synchronization, while its lifetime still belongs to the owner.

Measure input construction, driver compilation, owner publication and queue waiting separately. Warm starts alone do not prove that disk caching will remove the remaining cost. Reduce duplicate shader storage and allow owned specifications to move into cache storage without changing the existing borrowed-call API; add length/hash rejection only where profiles establish a benefit, retaining full equality to resolve collisions. Optional families must not delay the first basic picture, and driver work must not create visible hitches during play. Re-enable the default only after repeated integrated measurements and lifetime tests meet the gate.

Terrain and generated sprite effects now use the same inventory. Active terrain is First; unused terrain is Last. Sprite programs in the first scene are First and the rest of the catalog is Last. Specifications shared by two catalog entries retain the earlier loading order. Per-layer simulator tests prepare first, then draw without creating another pipeline; deliberately omitted entries and a disabled priority promotion are detected.


## Final validation and limits

On the integrated `a4ef7655` base plus terrain/glaze registration and the cache fast path: renderer 145/145, GPU 46/46, terrain 14/14, generated sprite effects 4/4, native Vulkan 68/68 with one Linux-only case skipped, and far-shadow probes 5/5 pass. Deliberately disabling priority promotion or omitting the terrain/catalog inventory is caught by the new tests, after which sources were restored. Fresh 2D and 3D game checks pass. The final root check identified missing `render.Prepares` forwarding in the lens example and, after its temporary correction, its `lens_check.work` caller. The coordinator owns those integration fixes, with the matching first-use example correction already on the prepared branch; they are not duplicated here. No final whole-workspace pass is claimed from this checkout. CI full verification remains pending; no full verification script or intentional real-device-loss test was run.

The native worker remains experimental and off. Browser startup measurements and basic-light-to-dynamic-light switching belong to the browser slice's integrated report. This report does not claim that the optional native preparation gate passed, that vendor disk caches were cleared, that process RAM measures pipeline VRAM, or that the original faint face bands were fixed.
