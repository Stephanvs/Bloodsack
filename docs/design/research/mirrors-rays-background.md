# Live scene reflections after the first picture

PASS for the real shared optional-pipeline route on desktop Edge. Live desktop and browser hosts start with Screen and switch only when both scene programs are ready. Keep Screen as the default. Exact runs, snapshots and manual browser captures wait for the programs instead of changing their picture according to compilation timing.

This uses the shared API from checked base `0723fc3f03b2b5853826010ae082b6ad1af565ab3b01506103f9cb4233088681` and host promotion fix `295c37ba038d0fc4f777291d938040c817c3c20e5bed7ec595d6312fc769320c`. [Real implementation data](mirrors-rays-late.json) records source and delivery hashes, all twelve visits, dispatched uniforms and picture metrics. No temporary renderer API or patch is needed. The earlier feasibility numbers remain below.

Both hosts benefit because the shared late queues let the existing picture continue while a selected optional program prepares. Both compute requests are made before testing either result. A ready source without its history still draws Screen. Film remembers source continuity separately for each view; the first scene frame gives source-witness validation and temporal accumulation a seen value of zero. Device recovery and exact pictures retain their existing rules.

The first real integration exposed a host bug: jobs already listed as Last were treated as scheduled and left behind unused inventory. The fix promotes them, removes the browser optional copy and preserves native totals. Native plans after First stay limited to one in flight, so an already sent plan cannot hide behind an unused worker backlog. A planned drawing-site request still sends its one demand notification.

## Real implementation measurements

Three paired card turns at 480 x 270, with mode order Screen/Scene, Scene/Screen, Screen/Scene. Each mode gets a fresh muted headless Edge process and profile, then a same-profile warm visit. The ordinary player loop supplies the first game and first actual scene picture; times end at their canvas submission's GPU completion. Cold means a fresh browser profile and empty localhost HTTP cache. HTTP max-age is 3600. System and driver caches were not cleared, and prior validation warmed driver caches. These are shared-machine rough costs. Screenshot checks run separately.

| Picture | Cold median (range), seconds | Warm median (range), seconds |
|---|---:|---:|
| Screen, first game | 3.661 (3.259 to 3.867) | 0.501 (0.465 to 0.585) |
| Scene choice, first game using Screen | 3.729 (3.586 to 3.949) | 0.515 (0.454 to 5.477) |
| Scene choice, first game using scene rays | 20.520 (18.327 to 27.310) | 0.662 (0.633 to 5.607) |

All six Scene visits first draw the actual game with Screen, before submitting scene rays. Loading precedes the game on all twelve visits. One warm Scene visit takes 5.477 seconds before its first game; that outlier remains in the range. The page status and canvas loading picture remain visible until the game. Deferral removes the long scene compilation from first-game readiness, not all browser startup costs.

After the first game through the first scene picture, the probe records 3,330 synchronous host steps, 3,324 actual player-step start gaps and 3,324 independent animation gaps. The actual player gap includes the loop's settling and GPU waits.

| Measure | Largest observed | Over 100 ms |
|---|---:|---:|
| Synchronous host step | 7.20 ms | 0 |
| Actual player-frame gap | 42.70 ms | 0 |
| Independent animation gap | 42.80 ms | 0 |

The same-core control wasm is 3,398,148 bytes, versus 3,703,782 with the optional adapter: 305,634 added raw bytes, or 89,313 at gzip level 6. These are a newer shared-core revision than the initial download measurement, whose values remain in the [original browser report](mirrors-rays-web.md).

## Real changeover and exact pictures

The functional run captures Screen, then Screen again four seconds later while the pair is pending. Immediately after the first scene-ray picture completes, it freezes the automatic loop and captures 32 more controlled live pictures. It reads real uploaded dispatch uniforms, including source validation and temporal history. Capturing pictures perturbs scheduling and makes no frame-time claim.

| Stage | Coloured mirror pixels | Mean brighter red/blue channel |
|---|---:|---:|
| First Screen game | 0 | 20.921 |
| Still compiling | 0 | 20.873 |
| First scene picture | 8,144 | 243.162 |
| Scene picture 32 | 8,303 | 251.050 |

The largest mean over all 33 scene pictures is 251.065, only 0.006% above the settled picture. Both actual seen uniforms are zero on the first scene frame and valid history resumes afterward. Independently forcing either real upload to 99 fails its named pre-changeover-history assertion. Two CPU faults are caught too: letting the source draw before its history is ready, and accepting the previous reflection source after a change. The per-view control also covers repeated calls and gaps.

| Screen while compiling | First scene picture | Scene picture 32 |
|---|---|---|
| ![Compiling](mirrors-rays-late-pictures/compiling.png) | ![First scene](mirrors-rays-late-pictures/scene-0.png) | ![Settled](mirrors-rays-late-pictures/scene-32.png) |

Exact manual execution passes on full devices, full limits without optional features, and the default four-storage device, including recovery of each without changing the saved world. Full and feature-free full devices submit 260 source plus 65 scene-history dispatches before capture and show 8,305 / 8,304 coloured pixels. Baseline submits no scene dispatch and shows zero. All six exact pictures, including recoveries, are pixel-identical to the initial pre-changeover exact pictures: zero changed pixels out of 777,600 compared. There are no host, browser or GPU errors.

Lens tests pass 58. Host promotion tests pass Web 16 and Platform 176, with six Linux-only cases skipped. Render's 176 existing cases pass; the corrected new planned-notification case passes separately. Four host-promotion faults and five reflection changeover faults are caught, with source bytes restored. Public API documentation is regenerated. Full repository verification remains pending CI.

Final review also keeps Screen history when the ray scene is unavailable, even after both programs are ready. The focused regression passes and deliberately restoring the wrong history selection fails at the GPU binding. This guard was added after the browser deliveries above; their recorded source hashes remain the measured version. The final guard does not change this fixture's available-ray path. Its final source hash is recorded separately in the data.

This small static fixture proves the measured responsiveness, source handover and recovery. Physical phones, browser steady-frame cost and a broad animated scene matrix remain unmeasured. Native adoption uses the tested shared worker/owner route; these timings are browser timings. The accepted lighting bias in the [desktop report](mirrors-rays.md) remains.

## Repeating the real proof

Build the [fixture](../../../examples/web_ray_check/README.md) normally with ScreenAndRays and build the same scene with only that choice changed to Screen. No temporary patch is required. Run each timing turn through the swarm card runner:

```text
node tools/web/rays-startup.mjs SCREEN_DELIVERY RAY_DELIVERY OUT/startup-N.json N --background
node tools/web/rays-changeover.mjs RAY_DELIVERY OUT/pictures
node tools/web/rays-changeover.mjs RAY_DELIVERY OUT/broken-source --break-source
node tools/web/rays-changeover.mjs RAY_DELIVERY OUT/broken-history --break-history
node tools/web/rays-prove.mjs RAY_DELIVERY OUT/exact
```

The two broken-upload commands must fail with their named history assertion. The timing tool stops if a synchronous step, actual player gap or independent animation gap exceeds 100 ms.

## Earlier throwaway feasibility

These earlier measurements used a temporary Last/cache-readiness guard on `a56264b092051d6c44a45b76c27b34f246501859ea80c6c04f88cc70c9077c2c`. The temporary API was removed. [Its historical data](mirrors-rays-background.json) preserves the measured wasm and source-patch hashes; the patch is not part of the repository. This phase established feasibility before the shared API was available.

## First picture and first unseen wall

Three paired card turns at 480 x 270 with the ordinary player loop. Mode order is Screen/Scene, Scene/Screen, Screen/Scene. Each mode gets a fresh muted headless Edge process and profile, then a same-profile warm visit. HTTP on localhost uses max-age 3600. System and driver caches were not cleared; earlier validation had warmed driver caches. These shared-machine rough costs measure navigation to GPU completion of the named game picture. Screenshot checks run separately.

| Picture | Cold median (range), seconds | Warm median (range), seconds |
|---|---:|---:|
| Screen, first game | 3.417 (3.126 to 3.884) | 0.463 (0.419 to 0.532) |
| Scene choice, first game using Screen | 3.423 (3.258 to 3.499) | 1.428 (0.457 to 2.352) |
| Scene choice, first game using scene rays | 21.326 (21.037 to 24.723) | 4.533 (3.547 to 5.472) |

The first game picture has no scene-ray dispatch in all six Scene visits. The actual source dispatch appears only after both programs finish. The cold first game starts about as soon as Screen. Warm startup still varies, including time before the canvas loading picture; deferring a shader does not remove that cost. Optional work waits for the host's two-second settled interval and compiles one request at a time.

## Running frames during compilation

After the first game picture and through the first scene picture, the probe records synchronous host-step work, start-to-start gaps of the actual player loop, and a separate requestAnimationFrame observer. There are 3,983 measured host steps, 3,977 actual player gaps and 3,977 independent animation gaps across the six Scene visits.

| Measure | Largest observed | Over 100 ms |
|---|---:|---:|
| Synchronous host step | 5.20 ms | 0 |
| Actual player-frame gap | 44.40 ms | 0 |
| Independent animation gap | 44.60 ms | 0 |

Cold scene pipeline compilation lasts about 14 to 18 seconds in these sequential-background turns, compared with about 22 seconds while all foreground preparation was active in the preceding experiment. This is a different schedule, not a shader change or an isolated compiler speedup. The game continues submitting ordinary Screen pictures while it waits. A static mirror fixture does not establish smooth animation of a moving game, or behaviour on another GPU, browser or phone.

## Changeover pictures and history

The functional run first captures Screen, then captures it again four seconds later while the scene pair is pending. After the first scene-ray picture completes, the probe freezes the automatic loop and captures 32 more controlled live pictures. It reads the real uploaded dispatch uniforms, including source validation and temporal history. Capturing pictures perturbs scheduling and makes no frame-time claim.

| Stage | Coloured mirror pixels | Mean brighter red/blue channel |
|---|---:|---:|
| First Screen game | 0 | 20.928 |
| Still compiling | 0 | 20.875 |
| First scene picture | 8,143 | 243.363 |
| Scene picture 32 | 8,305 | 251.046 |

Across all 33 scene pictures, the largest mean is 251.080, just 0.014% above the settled picture. The first scene frame gives both source validation and scene history a seen value of zero, so neither accepts pre-changeover samples. Later frames resume their valid history. Both deliberate faults are caught independently: changing the actual uploaded source seen value to 99 fails the source assertion; doing the same to the temporal seen value fails the history assertion. These faults modify the upload before WebGPU receives it, not just the observed proof rows.

| Screen while compiling | First scene picture | Scene picture 32 |
|---|---|---|
| ![Compiling](mirrors-rays-background-pictures/compiling.png) | ![First scene](mirrors-rays-background-pictures/scene-0.png) | ![Settled](mirrors-rays-background-pictures/scene-32.png) |

The brightness assertion rejects an overshoot above 110% of the settled region. The actual result is much closer. This small, static fixture proves this changeover and its history reset; it is not a broad motion, convergence or lighting proof. The accepted bias in the [desktop report](mirrors-rays.md) remains.
