# Running-picture measurement method

The follow-up [binding and upload repair](browser-frame-repair.md) records counted work, same-device pairs, minimum-device pictures, the loading-arena cap and lifecycle controls. Its read-only telemetry observes different GPU clocks and power states between sizes; it does not establish a cause for any individual inversion in the first table.

The first table is [browser-frame-before.md](browser-frame-before.md). Its JSON records keep the individual samples, CPU-load windows, submitted shader names, actual device requests and delivery hashes. The measured production code is joined base `e196753885e5d5938212237b9555ebf3a5764509afa11b7ab9468a957fae35f9` plus the first-live-water readiness repair `506791a52e1e91102f4eb07e000c8619d7f0e3b0eeb3e0b3e62b1c5a85ff4454`; subsequent fixture and timer commits do not change production performance behavior. The native binaries use the fixture source from `bb9a24ff101b3fdd90400e217438a291f303715b0219cd774491f9a4f13acd27` and the same production code. Blood is 0.0.30.

## Turns and scenes

Each of three rounds alternates Edge and native order by scene. Every command obtains and releases its own card scheduler turn. Other workers continue CPU work: the tables report measured system CPU-load ranges, with no claim that load was matched or quiet. The reported CPU number is the median of three turn means; GPU and native proxy numbers are medians of three turn medians. Brackets retain the full turn range. There is no statistical confidence interval.

The generated source fixtures live under `examples/frame_cost_*`. Browser and native use each fixture's normal update hooks and loan callback. Starter and four lamps run in Play. The three mirror modes use the same large mirror room; its mirror occupies much of the picture. The pool is the existing pond, pour and crate, without the separately registered demonstration glass pane. Sea contains two floating physics bodies under the existing sky. These are scene-work comparisons, not synchronized image captures at the same tick: browser shader preparation takes a different amount of live simulation time on each turn.

## Limits of the first look

The Edge GPU column cannot rank scenes or quality choices. Screen High reports 3.68 ms at 720p and 1.83 ms at 1080p, while terrain reports 2.25 and 1.52 ms. Something besides pixel count decides those elapsed times. A clock or power-state explanation remains a hypothesis until telemetry and paired controls support it. No GPU ranking or Save power decision is drawn from those columns.

Ordinary sea at 720p costs 3.53 ms of page work, versus 2.24 ms at baseline limits, with non-overlapping turn ranges. Their system CPU loads are 56..82% and 13..36% respectively, so this does not isolate a rendering-limit effect. Four Dynamic lamps remain the highest page-work median; starter, Low room and pond each have browser CPU ranges entirely above their corresponding native ranges. Repairs require paired old/new windows inside one card turn, alternating their order, and exact operation counts; milliseconds confirm the counts rather than replace them.

## Edge

`tools/web/frame-cost.mjs` starts an isolated, fresh, muted, headless Edge profile through the repository's Edge helper. Its server serves only one delivery and is closed with the profile. It sets a real canvas to 1280 x 720 or 1920 x 1080 at display density 1 and selects Full resolution. The normal `Host.start()` requestAnimationFrame loop performs updates and draws. Loading pictures, stopped games, diagnostics, missing requested programs and unfinished scene-ray changeover refuse a result.

After the complete picture and a pipeline cache stable for three seconds, 60 frames warm the path. Another 60 frames measure page work using the CDP TaskDuration difference; synchronous Host.step samples and frame start times are also retained. GPU-query instrumentation is inactive for this window. A separate 60-frame window measures GPU work with asynchronous timestamp/readback slots. Multiple submissions, including scene-ray work, are summed by their owning frame. Missing slots or incomplete frame timings refuse the result. No mapping blocks the page thread.

The timer adds `timestamp-query` if supported. This is the only optional feature added to a baseline rendering device; its four storage textures, 32 colour bytes per sample and eight storage buffers remain unchanged. GPU intervals are elapsed submission times, including synchronization within those submissions, rather than isolated shader busy time. Baseline limits on this desktop adapter establish neither mobile performance nor mobile compatibility.

An independent control alternates empty timestamp brackets and a real 1920 x 1080 canvas clear twice, 60 samples per batch. Empty medians are zero, with maxima about 0.001 ms; clear medians are about 0.002 and 0.006 ms, with a 0.023 ms maximum. This control does not explain the game rows' multi-millisecond ranges. Its source is `tools/web/frame-query-control.mjs`.

## Native D3D12

`tools/web/frame-native.blood.in` renders the same fixture offscreen without window or audio. A 60 Hz paced loop runs 120 fixed-duration frames. The first 60 warm the path. CPU measurements over the next 60 include update, loan callback, renderer recording and submit, and exclude the GPU completion wait. Stderr markers let `frame-turn.py` record system CPU load over that measured CPU window instead of startup.

SDL's D3D12 path does not expose hardware timestamps here. The separately labelled rendering completion proxy uses the existing `Renderer.measure_frame`: five intervals of 16 repeated recorded draws, subtracting an empty submission. It includes a completion path and must not be interpreted as native hardware GPU timestamps or subtracted directly from the Edge timestamp column. Baseline starter and sea comparisons reuse their matching ordinary native results.

## Attribution and checks

Optional `--profile` instruments active synchronous steps and collects a Chrome CPU profile. Inclusive wrapper times overlap and must not be added together. Profiled results are explicitly marked and refused by the first-table validator. The normal delivery contains none of this instrumentation.

`frame_results_test.py` accepts a complete record and deliberately rejects loading frames, diagnostics, timestamp holes, exhausted query slots, profiled timings and incomplete native windows. The real first-live-water tests additionally caught and repaired late depth, pool and sea programs before accepted data collection. Full repository verification remains pending CI.
