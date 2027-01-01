ISSUES

# SDL first use with fresh programs

Fresh programs can stop an already running spatial game. Loading them before play is justified; spreading the ordinary 40 to 80 ms of first-frame setup alone would not have justified it.

Measured source: `8f45bf88fdb50ecf5ac426b17872e2ef4aa755583a3b541f6ed01b781c890124`, branch `feature/swarm-1-bones-graphics-layer-under-our`, base `bf1769116d55fbdf7fbbc5cd4cab01b4ce8d3131d690bfe8d2cb1ec89a4bc7e1`. The executable was built immediately before committing the unchanged probe sources. Its build record therefore names the base; its fixture hash is `1dbdf0c36fceb63f7950d99f174f1373d2232391ef101340b5d59dc273c40b06` and executable hash is `dde3af04efaa210ad40e328dfd3cdd60b5598dc7a0f065f18aac87555972206a`.

## Method and evidence

Fifteen fresh optimized processes, three per case, in forward, reverse, then forward case order: 8,640 frames and 423 successful creation calls, covering 141 program/specification combinations. Each process receives a different Slang constant, including across cases. No cache was removed, disabled or relocated. Blood 0.0.27, Slang 2026.24.2, SDL 3.4.22, Direct3D 12 and the same hardware/settings as [the warm baseline](sdl-first-use.md).

`fresh_shaders.py` compiles private copies using the production compiler options. An inactive branch checks a very large instance/primitive number, or a compute dispatch coordinate outside this fixture's bounds. Every optimized DXIL assembly retains that condition and its changed constant. All 483 compiled bodies differ from their originals; 462 are actually substituted, with zero missing mappings. Extra bodies result from shared entry names in different packages. Replacement matches the complete original bytes, not a possibly shared name. The final new bodies were not submitted before timing.

These are synthetic first-use programs, not a measurement of a pristine player's driver cache. There is no public counter identifying each vendor cache hit. Changed bytes alone would not prove a miss. Here, repeated hundreds-of-milliseconds first submissions, followed by roughly 1 ms creation of the same bodies/specifications in the later picture checks, establish a substantial first-use cost. A simple call that remains quick cannot individually be classified as a hit or miss. The inactive branch also changes the program, so these numbers must not be presented as the exact first-install cost of the unmodified shaders.

All accepted timing ran in three `card.py` turns after the coordinator stopped the other workers. Total CPU was 13.7928% mean and 18.6965% maximum over the preceding five-second sample. Each card turn was below two minutes. The interval was released immediately after turn three, before analysis. Screenshot runs and their readback/PNG costs are excluded from accepted timings.

The probe uses a hidden 1280 by 720 real-time host at 60 Hz with dummy sound, no pipeline preparation, and default rendering quality/jitter. Its driver timer includes the native input structures, SDL shader objects, root signature and complete PSO creation. Replacement lookup precedes that timer and has its own CPU scope. Its frame timer starts after host pacing and ends after present. Thus opening-frame-zero creation is counted among programs but is outside frame-one work.

The previous spatial FX fixture lent its empty GPU stage on frame one, eagerly opening its whole bank. This version lends it only with the first burst. It still learns all 13 spatial and three flat library effects and introduces them in order. This controlled initialization change makes genuinely late creation observable; the old eager warm fixture is not a matched comparison for its late frame.

## Creation and late frames

Milliseconds; totals and worst-frame columns are medians of three processes. The final column is the largest individual call in any of them.

| Case | Specifications | Warm creation total | Fresh creation total | Fresh worst frame | Largest fresh call |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3D starter | 42 | 27.5763 | 3052.9053 | 3088.9664 | 567.5579 |
| Harbour | 29 | 18.1665 | 1001.1937 | 1013.5018 | 263.5389 |
| Spatial FX | 68 | 38.1319 | 3196.7070 | 2262.9387 | 420.6280 |
| Flat FX | 1 | 0.8818 | 38.2453 | 2.3004 | 40.6193 |
| Swarm 2D | 1 | 1.1891 | 37.5525 | 4.0184 | 40.8404 |

Starter's first frames took 3088.9664, 2869.5621 and 3898.6411 ms, all on `Page.Loading`. Its third process also had 23.4715 and 21.3490 ms title frames, with no pipeline creation. Harbour's first frames took 1019.4974, 1013.5018 and 964.4532 ms, all on `Page.Loading`; there were no other late frames. Neither flat case had a frame over 16.6667 ms. Their sole pipeline was created while opening, before frame one.

The delayed spatial bank caused these later stalls on the first `campfire` burst:

| Process | Frame | Frame ms | 46 creation calls, ms | Remainder ms |
| --- | ---: | ---: | ---: | ---: |
| 1 | 28 | 2195.8343 | 2147.0548 | 48.7795 |
| 2 | 27 | 2262.9387 | 2209.7281 | 53.2106 |
| 3 | 28 | 2368.1220 | 2318.7864 | 49.3356 |

Its opening 3D ground scene had also taken 946.8724 to 981.1538 ms on frame one. Subsequent library effects made no new pipelines because that first loan opens the whole learned bank. A real-time stall catches simulation up, so the first burst has a slightly different presented-frame index in each process.

The slowest single call was starter `cover_vs/direct_rays_fs`, 567.5579 ms. Others include `cover_vs/direct_fs` at 475.1277 ms and FX `dress_cs` at 420.6280 ms. One program already exceeds a loading animation frame, and the maximum exceeds half a second. A drawing-thread scheduler can avoid a multi-second batch, but cannot make these individual calls preemptible. A strict sub-half-second bound for every loading update is unsupported.

The opening `flat_vs/flat_fs` painter took 27.8093 to 43.7736 ms across these fresh processes. This supports opening a minimal loading picture before the spatial set, with end-to-end startup still to be measured. It does not justify delaying a plain 2D game with a new loading inventory.

Every program name, specification, phase, presented-frame index and all three samples are in [the CSV](sdl-fresh-first-use.csv). [The JSON](sdl-fresh-first-use.json) also records late frames, all shader hashes and the detailed cost scopes.

## What remains of the first frame

Private copies of platform, renderer and screen source add nested CPU scopes. The following are medians of exclusive times, in ms; medians of separate columns need not sum to the median total. Shader substitution is fixture overhead, not a proposed engine cost.

| First-frame work | 3D starter | Harbour | Spatial FX, before bank |
| --- | ---: | ---: | ---: |
| Textures and targets | 23.5553 | 14.1821 | 13.0072 |
| Buffers and samplers | 7.0322 | 1.1206 | 0.8045 |
| Upload staging, mapping, writes and recording copies | 1.7926 | 0.9657 | 0.4908 |
| Submissions, including any waits inside SDL | 12.7450 | 1.5357 | 1.4660 |
| Plan construction | 0.1104 | 0.0850 | 0.0620 |
| Plan ordering and resource bookkeeping | 1.4584 | 1.0293 | 1.1775 |
| Game and menu construction, including font layout | 19.2661 | 14.9042 | 0.0964 |
| Font-atlas loan and screen CPU assembly | 0.5536 | 0.5167 | 0 |
| Model/image CPU arrivals and requests | 0.0306 | 0.0357 | 0.0099 |
| Other CPU and command recording | 15.4818 | 7.5466 | 7.3433 |
| Fixture shader replacement | 0.8045 | 0.3187 | 0.2459 |
| Complete frame minus creation calls | 80.7217 | 43.7586 | 24.9118 |

No explicit `Gpu.wait` or readback occurred in those first frames. SDL submission may wait internally; these CPU timers do not split its driver work from such waits. The initial game/menu scope includes font layout and game work, not an isolated font rasterizer timer. Atlas cloning is separately measured, and its GPU allocations/copies are assigned to their resource categories. Background model parsing is outside the first-frame main-thread interval. The real-time first frames have no arrived model/image upload yet; those arrive later. Initial built-in geometry allocation/upload is part of the buffer, upload and command-recording categories.

The source scopes also record the next host's tiny asset collection under the preceding frame index. The JSON retains a signed boundary adjustment instead of claiming perfect closure: at most 0.0142 ms negative for frame one and 0.0626 ms positive at the late FX introduction. This is immaterial to the tens-of-ms breakdown, but precludes treating every sub-microsecond value as an isolated cost.

The warm baseline's remainders were 73.4120, 37.8639 and 48.9347 ms. These are consistent in scale with the new breakdown, but not a subtraction experiment: the new source scopes add overhead and the FX bank moved out of frame one. At its late introduction, extra targets/buffers and uploads account for about 32 ms, submissions for 7 to 10 ms and other CPU/recording for about 9 ms. This explains why the earlier eager FX opening also had a remainder near 49 ms. Cold starter's third frame-one remainder was an outlier at 168.6046 ms, so the ranges are retained.

There is no complete previous game picture during frame-one work. `Window.open` precedes GPU/renderer setup; `draw_picture` submits only after the first complete draw returns. This fixture has no surface at all, so it is a read-back/CPU experiment, not a compositor latency measurement. The visible desktop path has the same draw-before-submit ordering. The ordinary 40 to 80 ms of setup happens at opening; it is the multi-second program creation, especially after play begins, that calls for a remedy.

## Picture checks and limits

After timing, each of the three already-submitted shader sets was replayed with fixed input and the original initialization schedule of this new fixture. Each is compared with the same base-shader exact run: 213 PNG pairs at 1280 by 720, all byte-identical, and 15 byte-identical final states. This is stronger than the repository's six-channel-value picture tolerance. Captures include visible Play in both games and the particle sequence, not only title/loading pages. The comparison's deliberate wrong-particle-frame fault was refused. The exact-byte replacement self-check passes; replacing fresh bodies with unchanged originals makes that check fail.

Exact screenshot runs change timing/history policy and include readback/PNG costs; their frame times are not performance samples. They establish the visually inactive constant and unchanged state, not the physical display's behavior during a stall. A matching set of these shaders needs no fresh cache entries for verification after timing.

The SDL threading finding remains unchanged: official documentation and pinned 3.4.22 source do not establish portable concurrent pipeline creation permission. No SDL worker was enabled. Full CI verification remains pending. The warm CSV/JSON are preserved unchanged.
