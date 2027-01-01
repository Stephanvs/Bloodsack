# Pipeline preparation

Preparation and drawing use one complete-specification device cache. A rendering layer contributes through `render.Prepares`, independently of its drawing passes. Existing custom drawing layers need no new method. A tool can prepare its provided inventory with `Renderer.prepare`; hosts use `Renderer.preparation_for(scene)` to order it for the first picture.

Native Vulkan compiles immutable C inputs on a persistent worker. Input construction, publication, validation, cancellation and device closure remain on the owner thread. Inputs are constructed in portions of at most eight milliseconds, apart from an indivisible driver call; Later inputs wait until First is ready. A drawing request after First supersedes a queued request or joins only its exact in-flight compilation. It never waits for the remaining inventory. Disabled modes are Last. Exact runs keep on-demand compilation.

SDL desktop keeps on-demand compilation. The trial policy that compiled its entire inventory in owner-thread portions made the first picture substantially slower: one cold 3D starter observation rose from 2,442 to 6,981 ms on D3D12. Eight-millisecond portions cannot bound an individual driver call. The native worker and browser async protocol remain enabled; this report makes no claim that SDL compilation became asynchronous.

An asset-free title counts First only. A loading page with named assets also counts Later. Unused flat lighting and bounce are Last; darkness, lamps or bounce in the first scene promote the relevant specifications to First. First completion releases drawing even while Later and Last remain. The complete default native inventory contains 23 flat or 165 spatial specifications, including disabled settings and supported multisample variants. Preparing every specification therefore has a measurable memory cost.

## SDL source inspection

The engine pins SDL 3.4.22 in `engine/platform/vendor/sdl3/SOURCE.md`. This inspection used the local source copies supplied by the earlier black-picture investigation, whose report identifies them as 3.4.22. The tag was not independently verified against a downloaded source archive in this task. SHA-256: D3D12 `567885ba50ef208feb03166a4fac0fa41f40386f5f64ec201034ce9366233a5e`; Vulkan `bba38d665004c052b7d445865cb8dec756115b733c1efa773c4d373223ad3ff3`.

In `src/gpu/d3d12/SDL_gpu_d3d12.c`, compute creation starts at line 2965 and graphics creation at 3205. Each builds a separate root signature and pipeline object. The graphics PSO device call is at 3288. The staging descriptor pool locks allocation and expansion at 3186 through 3200; other descriptor-pool accesses also have pool locks. Pipeline references use atomics. Deferred destruction uses the renderer's disposal lock. There is no single global creation lock around those two creation functions, and no shared PSO cache in them.

In `src/gpu/vulkan/SDL_gpu_vulkan.c`, descriptor-set layout lookup locks at 3865, graphics pipeline layout lookup at 4001, and compute pipeline layout lookup at 4121. Graphics creation starts at 6333 and compute creation at 6687. Graphics creation uses a separate transient render pass and passes a null pipeline cache to `vkCreateGraphicsPipelines` at 6617; the source explicitly leaves pipeline caching as a TODO. These locks are evidence about particular shared tables. They do not establish a public thread-safety guarantee for every reachable operation, device loss or simultaneous disposal.

No SDL worker use follows from this inspection. The upstream question is whether shader and graphics/compute pipeline creation on an existing device is supported concurrently with rendering, including properties, error handling, device loss and release, and which caller lifetime requirements apply.

## Measurement method

Each sample is a fresh process that opens two complete game/device sessions, each running 600 paced hidden frames with dummy audio. The first is called cold process/objects; the second has warmed native libraries. Vendor disk caches are retained. This is not a cache-cleared driver comparison. Before and after use byte-identical game programs and assets. GPU time is scheduled one process pair per shared turn, allowing other workers between turns. No compiler job runs alongside these measurements.

The host reports elapsed time from opening to its first complete game submission, worst game/CPU work through submission during the first ten seconds, and longest interval between complete game submissions in that interval. Hidden submissions do not measure compositor visibility. A zero interval when the first picture arrives after ten seconds means no comparable interval was observed. Process private and working memory are sampled every five milliseconds. Driver-owned pipeline VRAM is not separately observable through this measurement.

Repaired measurements and final validation are pending.
