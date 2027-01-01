# Programs first needed during play

A layer can first appear after the initial picture, as when a second level is the first with paged terrain. Its programs belong to the same device cache and compiler queues as initial preparation. They do not restart loading or frame history.

`Frame.pipeline_when_ready(mut g, name) { => spec }?` and `Frame.compute_pipeline_when_ready(mut g, name) { => shader }?` return `Some` when the exact request is ready. Otherwise a scheduled live renderer records that job once and returns `None`. The layer leaves that part of its picture out while the existing scene continues. A factory is not called again while its named request remains pending. Two names for the same complete job produce one host request.

Ask for every related program before deciding whether to draw a family. In particular, colour and shadow must become visible in the same picture. A ready colour program alone is insufficient. Real compiler failures remain errors at the drawing site.

The host takes `Renderer.take_pipeline_requests()` after submitting the picture. The desktop places new exact jobs ahead of optional waiting work in its existing worker or owner queue. The browser gives late jobs an immediate preparation turn, separate from quiet-time optional work. Neither adds these jobs to the First loading gate. Existing inventories and pending native plans are deduplicated by complete code, layout, fixed state and device.

A program already listed as Last is promoted when a picture asks for it. The browser removes its optional copy; the desktop moves its waiting job without increasing the total. After First, the native worker holds only one plan in flight, so an already sent plan cannot sit behind unused work. A planned drawing-site request still sends its one notification; the host decides whether it owns waiting work that can move.

Exact renderers, snapshots, and callers without a scheduled host prepare requested programs at once. Browser manual pictures select synchronous WebGPU creation for these drawing requests, while inventory preparation remains asynchronous. A synchronous result supersedes an unfinished asynchronous result for the same request. A backend that still returns pending on the exact path is refused by name rather than producing a picture whose contents depend on timing.

Ordinary `Frame.pipeline` and `Frame.compute_pipeline` retain their existing missing-inventory diagnostics. The new route is an explicit drawing-site request, with no new operation on `render.Passes` and no preparation revision for a layer to maintain.

Regressions cover continued complete pictures while draw and compute programs are pending, alias deduplication, exact and snapshot behavior, native worker and owner intake, browser late intake, full job identity, and a queued native plan. JavaScript tests cover the exact browser phase and an obsolete background rejection after synchronous completion.

Ground uses this route for each active storage/material family. It asks for storage and inline colour, near shadows, far shadows and its shared numeric-image program in the prepare pass. A family's geometry waits until all are ready. An ordinary-only initial inventory excludes paged programs; a paged-only inventory excludes ordinary programs. The initially absent family is requested when it is first lent, without refreshing the opening inventory.

The layer publishes shadow-caster bounds only while that family's programs are ready. Publishing an unready caster would let far maps clear and cache a picture without its geometry; readiness would then change no caster mark. Holding its record back makes arrival change the list and refresh both distant layers. Paged accuracy notes follow the same readiness rule.

`examples/web_ground_late` proves both arrival orders against a controlled simulated driver and real offscreen Direct3D12. Its new colour programs finish while all four new shadow programs are held. Existing colour and shadows keep drawing, the new geometry stays absent, then both parts appear after release. The Edge proof repeats this on full and baseline devices by holding actual `createRenderPipelineAsync` promises and auditing submitted commands. All four cases pass with no problems or GPU diagnostics and no world or frame-count change during compilation waits. [The terrain evidence](ground-results.md#terrain-first-lent-during-play) records the picture checks. Full verification remains pending CI.
