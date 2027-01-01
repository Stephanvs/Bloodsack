ISSUES

# SDL loading before play

Preparing the chosen programs removes the delayed effects bank's multi-second first-use stop. It shows a progress picture early and keeps play behind loading until the chosen work is ready. It does not promise a smooth loading animation or eliminate first-use resource work.

Corrected measured source: `d67da6c52a39ffe511dbdcbfdf3f2735d10664687f5eec92dc372cfec68543a3`, branch `feature/swarm-1-bones-graphics-layer-under-our`, base `c6c7392a47dc86d223cd09a6b28b1805e3f972024b33fba6b280ddb015a34552`. Blood 0.0.27, Slang 2026.24.2, SDL 3.4.22 and Direct3D 12 remain pinned. The optimized executable and fixture hashes are in [the compact JSON](sdl-loading.json), alongside one row per process, loading-order counts and shader hashes. [The CSV](sdl-loading.csv) names every creation call and complete fixed-state variant without duplicating them in the JSON.

## Method

Three bounded `card.py` turns, in forward, reverse, then forward case order. Each turn ran a fresh starter process followed by a warm process with exactly those shader bodies, the equivalent fresh/warm delayed-effects pair, and an original-program Swarm 2D control. Fifteen processes presented 9,720 frames and made 2,535 successful pipeline calls, including the separately measured optional group. No cache was removed, disabled or relocated. All six final fresh shader sets remained unsubmitted until their accepted turn. Their 768 optimized DXIL bodies retain the inactive guard; 741 bodies were substituted with zero missing mappings.

The corrected run's preceding five-second total CPU sample was 6.0455% mean and 13.0469% maximum. Each card turn was bounded to 115 seconds. The quiet interval was released immediately after turn three, before analysis. All runs used a hidden 1280 by 720 real-time host at 60 Hz with dummy sound and default rendering quality and jitter. Hidden runs submit/read back offscreen; these are not measurements of physical display or compositor latency.

The production scheduler runs on the drawing thread in eight-millisecond portions. One driver call is indivisible. SDL waits for First and Later only; it neither waits for nor background-compiles Last. The fixture measures Last privately after its final game picture and state, subtracting that optional interval from the last frame. That measurement is not production behavior.

## Corrected opening and play

Milliseconds, medians of three processes, comparing the original demand-only host with the corrected loading implementation. The common opening clock starts just after SDL initialization. The first-picture column compares the old complete game picture with the new minimal progress picture. Play possible means a completed Title picture in starter, or the first ordinary ground picture in page-free FX; scripted Enter delay is excluded. Worst Play excludes loading, Title and End pages, and its work excludes pacing.

| Case | First picture, original / corrected | Play possible, original / corrected | Longest loading-picture gap, corrected | Worst frame in play, original / corrected |
| --- | ---: | ---: | ---: | ---: |
| Starter, fresh | 3312.367 / 162.314 | 3320.382 / 2875.972 | 290.732 | 3.053 / 9.734 |
| Starter, warm | 300.100 / 183.199 | 307.825 / 335.143 | 40.608 | 3.023 / 2.214 |
| Delayed FX, fresh | 1228.341 / 140.673 | 1228.341 / 3066.412 | 255.084 | 2262.939 / 25.167 |
| FX, warm | 294.815 / 174.016 | 294.815 / 308.781 | 40.360 | 7.521 / 23.377 |

Starter's earlier 552 ms fresh opening penalty is gone in this measured corrected build: play is possible 444.409 ms earlier than the original demand-only host and 996.428 ms earlier than before the model trim. Warm starter retains 27.318 ms of additional opening latency, down from 68.041 ms before the trim. These are repeated complete-configuration measurements with different synthetic fresh shader bodies, not an isolated subtraction experiment. The ordinary first-few-frame recording tail still exists in fresh starter; the warm run's worst Play median is 2.214 ms, with no claim that caching alone caused that change.

All twelve corrected spatial processes create zero programs after their first complete game picture. All thirteen spatial library effects appear. Three 2D controls still create one program, no inventory and no loading frames. Corrected functional proof contains eight starter and twenty FX retained pictures, all byte-identical to replay with the actual recorded inputs and default jitter, and two byte-identical final states. Screenshot costs are excluded from timing.

Corrected fresh starter progress appears in 146.413 to 252.829 ms and play is possible in 2821.533 to 3214.307 ms. Fresh FX progress appears in 137.589 to 149.673 ms and play is possible in 2968.430 to 3140.952 ms. The largest gap between loading pictures is 388.574 ms for starter and 307.784 ms for FX; the largest selected individual calls are 387.975 and 302.646 ms. A loading update still cannot divide one of those calls.

On the independent fixture-setup / window-created clocks, corrected first-progress medians are 418.217 / 151.434 ms for fresh starter, 442.144 / 171.490 ms warm starter, 392.615 / 128.566 ms fresh FX, and 434.859 / 161.837 ms warm FX. These measure command submission, not the physical display.

## Before the model trim

This earlier measured version used `a64da075cdf78e827a636df9ccf8226ee54d299bd576afa02d1e760d73c2a81f`, base `4228be41fda95226cb3c209e15460ab4a664cf3555391be678cdd4cf64638941`. Its process rows and hashes remain in [the before-trim JSON](sdl-loading-before-trim.json), and its complete creation calls remain in [the before-trim CSV](sdl-loading-before-trim.csv). Its separate five-second CPU sample was 6.1279% mean, 11.2991% maximum. The values below are retained without relabelling them as corrected results.

Milliseconds, medians of three processes. Each cell gives old demand-only result, then prepared result. The opening clock is the existing host clock immediately after SDL initialization. The first-picture column compares the old complete game picture with the new minimal host progress picture; the old host had no early progress picture. Play possible means a completed Title picture in the starter, or the first ordinary ground picture in the page-free effects fixture. It excludes the scripted delay before Enter. Frame work excludes the host pacing wait.

| Case | First picture, old / prepared | Play possible, old / prepared | Longest loading-picture gap, prepared | Worst frame in play, old / prepared |
| --- | ---: | ---: | ---: | ---: |
| Starter, fresh | 3312.367 / 186.081 | 3320.382 / 3872.400 | 272.743 | 3.053 / 9.726 |
| Starter, warm | 300.100 / 188.542 | 307.825 / 375.865 | 46.369 | 3.023 / 10.005 |
| Delayed FX, fresh | 1228.341 / 144.468 | 1228.341 / 4302.936 | 310.327 | 2262.939 / 25.936 |
| FX, warm | 294.815 / 173.603 | 294.815 / 336.028 | 41.232 | 7.521 / 21.845 |

There is no old gap between two loading pictures to put beside the new one: the starter made one complete loading picture and then its title, and page-free FX had no loading sequence. The old warm FX fixture opened its empty learned bank on frame one; the new and old fresh fixtures first show it with the first burst. The warm FX play columns therefore do not form a matched delayed-loan comparison. The older source also precedes the shared incremental glyph implementation. These comparisons describe the observed complete configurations; they are not isolated speed ratios for one changed function.

Fresh starter first progress ranged from 144.200 to 218.893 ms; play possible from 3626.023 to 4348.686 ms. Fresh FX ranged from 142.499 to 239.954 ms for progress and 4050.902 to 4403.963 ms for play. The largest observed gap between progress pictures was 339.588 ms in starter and 313.780 ms in FX. Largest selected creation calls were 386.294 and 309.219 ms respectively. The earlier unprepared study saw 567.558 ms in one call. Neither study supports a frame-rate loading guarantee.

The new fixture additionally measures from just before host setup and from window creation. First progress medians on those clocks were 447.189 / 175.725 ms for fresh starter, 455.450 / 175.950 ms warm starter, 395.486 / 132.757 ms fresh FX, and 432.643 / 163.730 ms warm FX. The earlier fixtures did not record those two clocks, so their values cannot be reconstructed.

## Chosen and optional work

Corrected complete specifications and median creation milliseconds. Counts include the already-opening painter in the chosen group. Last is measured only by the private fixture after the final game picture/state.

| Case | First | Later | Last | Chosen calls | Fresh chosen ms | Warm chosen ms | Fresh optional ms | Warm optional ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Starter, corrected | 22 | 33 | 156 | 55 | 2542.638 | 33.025 | 3517.483 | 35.788 |
| Delayed FX, corrected | 21 | 59 | 131 | 80 | 2779.464 | 41.865 | 2306.264 | 29.966 |

Some retained starter families never bind in this particular game but can become visible without a model arrival. Their corrected fresh creation totals, medians of three sums, are: future unmapped-lamp ray shadows (`direct_rays_fs`, `shade_rays_cs`, `shade_steady_cs`, `shade_smooth_cs`) 543.335 ms; six card/band ways 54.355 ms; puffs 25.411 ms; five sprite paint/blend variants 41.171 ms; and shared surface lighting (`given_fs`) 166.421 ms. They remain prepared. The CSV keeps each specification and sample so a future policy decision can treat an expensive family separately.

Before the trim:

Counts are complete specifications. Creation milliseconds are medians, including the already-opening painter in the chosen group.

| Case | First | Later | Last | Chosen calls | Fresh chosen ms | Warm chosen ms | Fresh optional ms | Warm optional ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Starter | 29 | 69 | 113 | 98 | 3478.270 | 44.941 | 2714.393 | 25.734 |
| Delayed FX | 28 | 95 | 88 | 123 | 3841.697 | 50.127 | 1209.470 | 17.323 |

The old demand-only starter made 42 specifications and delayed FX made 68. Preparing currently includes possible families beyond those the complete run actually draws. Complete formats, blending, depth, mirroring and shader names are retained in the CSV; the JSON retains loading-order counts. Disabled settings remain Last. In particular Dynamic's glass family and pane variants are Last for this opaque starter.

A separate functional driver audit records actual graphics/compute bindings across all 720 starter frames. It finds 35 of those 98 specifications bound, with 63 never bound. This audit is not an accepted timing sample. Matching its exact specifications to the accepted timing runs gives this classification; creation milliseconds below are medians of the sums in each group, so separate medians need not sum to the median total.

| Bound in the run | Kept because it can appear at any time | Left out because no loaded model has it, or no diagnostic view is selected |
| --- | --- | --- |
| 35 specifications; fresh 1775.811 ms; warm 22.560 ms | 20 specifications; fresh 856.748 ms; warm 9.017 ms | 43 specifications; fresh 848.138 ms; warm 14.275 ms |
| Opaque models, basic and Dynamic lighting, environment, Film, flat painter and the lent menu | Six card/band ways, puffs, five paint/blend ways, active ray-shadow variants and wipe, plain far shadows, shared surface light and ordinary tone | Twenty core glass/veil states, fifteen cluster states, six bent/cut shadow states, two diagnostic views |

[The inventory CSV](sdl-loading-inventory.csv) lists every one of the 98 complete specifications, its category/reason and all three fresh/warm costs. Dynamic's active ray-shadow family remains even though this particular run never needs to bind it: a new unmapped lamp must not cause compilation in play. Cards, bands, puffs, sprite blend ways and darkness likewise remain available without requiring an author declaration.

The subsequent model-based correction moves the 43 ruled-out specifications to Last. It considers every loaded model, including one not drawn until a later spawn, and includes cut-out transitions of loaded levels. Shadow, lamp-map and glass factories follow the same metadata instead of eagerly constructing absent bent/cut variants. A new model state arriving later may create its newly required programs on demand. A diagnostic view selected in the renderer still requests its programs. Cluster drawing is prepared when any loaded model has a clustered form, even if the first scene does not draw it.

World caches the model kinds, mirrored kinds and bending/glass/transparency/cluster flags. Arrival, replacement, retirement and a newly uploaded level list refresh them; ordinary drawing borrows the cached kind slices and reads flags. It neither walks all loaded models nor allocates a kind list per shadow or lamp pass. Older versions that still serve a pose remain represented until they retire.

Before the corrected build was measured, the original 552.019 ms fresh opening penalty minus the omitted group's 848.138 ms creation contribution suggested a residual of about -296 ms; the analogous warm estimate was about 54 ms. Those were arithmetic attributions. The corrected main table now supersedes them with actual residuals of -444.409 ms fresh and +27.318 ms warm, including the changed pacing and portion boundaries.

## The first play frames before the trim

The worst accepted starter Play frames were fresh 62 / 61 / 62, at 9.714 / 12.077 / 9.726 ms, and warm 9 / 9 / 13, at 10.005 / 10.503 / 3.144 ms. They occur in the first few Play submissions. There are no program creations in them. The fresh samples make no textures, buffers or staging allocations there; 7.303 / 8.907 / 7.551 ms is inside ordinary pass recording, with about 0.6 ms of upload mapping and 0.8 to 1.1 ms of submission. The first two warm samples also spend about 3.44 ms preparing new UI glyphs and make one atlas texture; the third spends 1.714 ms in the font loan.

Separate per-pass probes, both with and without binding tracking, locate the initial command-recording tail in light lists, the empty shade-history clears and the Film glow passes. The full-light transition and its large resource allocation happen earlier at Title entry. The probes add CPU scopes and run without quiet, so their times are diagnostic rather than new performance samples. No evidence currently supports attributing the whole accepted difference to one newly introduced operation, or choosing a fixed number of hidden frames that would eliminate it. The implementation therefore does not advance histories speculatively or claim that this remaining tail is fixed.

No ordinary program was created after the first complete game picture in any of the twelve spatial processes. All thirteen spatial library effects appeared. Declaring the hidden bank also opens its buffers, sprites and learned tables without advancing its pending steps. Its first visible campfire still costs 23.608 to 31.124 ms fresh, and 20.602 to 23.372 ms warm, with zero pipeline creation. Starter title entry costs 47.914 to 60.046 ms; the largest measured categories there are target textures, buffers and submissions. These remaining stops are not shader compilation.

## Pictures, fallback and limits

Functional captures use original programs, actual recorded post-script `FrameIn` values and default quality/jitter. Replay skips the same initial prefix of minimal loading submissions and preloads the same chosen programs before its first ordinary draw. Starter's eight retained pictures and effects' twenty-one pictures are byte-identical; both final states are exact. Deliberately replacing a replayed effects picture with the wrong retained frame is detected. Screenshot/readback costs are excluded from accepted timing. The earlier [fresh-program study](sdl-fresh-first-use.md) separately established the inactive guard with 213 byte-identical PNG pairs.

The no-inventory author-layer test completes its readback, keeps the game advancing and reports its missing program once. Removing that diagnostic makes the test fail. A real starter with a loading page and `air.Outdoors` reaches Play in 229 of its 240 functional frames and exits successfully, naming nineteen on-demand program gaps once each. Those gaps can stop drawing briefly; they no longer end the game. Optional-layer inventories follow separately.

Three plain 2D controls each make one pipeline, collect no inventory and submit no loading frames. They have no frame work over 16.6667 ms. The host progress picture contains no untranslated words. It temporarily replaces a game's own loading page, potentially for several seconds; the guide now says so. A page-free spatial game holds its clock after the bootstrap scene identifies itself, while input/window/files continue. The initial bootstrap tick is still required to learn that dimension.

Package checks for the implementation: render/platform 319 passed with six Linux-only skips, light 66 passed, vfx/scenery 20 passed, and the final GPU/platform correction 215 passed with six Linux-only skips. Seven inventory/clock/first-picture negative controls and the missing-warning control failed as intended before restoration. Full CI verification remains pending. Official SDL 3.4.22 documentation/source still does not establish portable concurrent pipeline creation permission; no SDL worker was introduced.

After the model-based trim, render/light passed 218 tests. The vgeo/platform run passed 198 cases and found one obsolete progress-count expectation; its replacement asserts completed file/program progress and exact replay, and passes its targeted run. Six Linux-only cases remain skipped. The new loaded-model consequence test also fails when the inventory deliberately forgets the loaded cut-out, and its source is restored byte-for-byte afterward.
