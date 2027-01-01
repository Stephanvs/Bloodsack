# Reflections of unseen things through shared rays

PASS for the optional desktop adapter. Adopt it for desktop players who choose it; keep screen reflections as the default. [The later browser follow-up](mirrors-rays-web.md) records actual software-ray execution, recovery, startup and download cost separately from these desktop measurements.

Implementation `8ab38dabb4f08e2319c50dc15cc7eafd57c4507b604c3da15e4d90f98f613a80`, on base `59321f50810cffcff7deff936acd851676d079f60ba7a0e213a10f8f7701e4bd` with the preceding Low setting. [Exact data](mirrors-rays.json) includes the measured binary hash, all 576 timestamp samples, the lossless picture hashes and the inspection metrics. The later change to stale retained-handle diagnostics does not affect the measured adapter or shaders.

```blood
lens.Camera.set_player(lens.Player { reflections: .ScreenAndRays })
```

`platform.Native` supplies `lens.SceneReflections`. A custom renderer provides it after Film and `rays.Tracing`. The adapter borrows the same Room as other ray features and the same field that Dynamic publishes for the frame. It makes no second scene or field. Screen results come first; scene rays fill missing coverage, and the sky supplies misses. Dynamic retains the accepted smooth ownership handover over roughness 0.3 to 0.5. Off, Screen, Low, MSAA and devices with four storage textures join no ray scene. Film without the adapter keeps the screen method.

The kept witness remains RGBA16. A scene hit stores three half coordinates relative to the eye, a deterministic source-luminance key and an approximate strength; a reserved opaque half code identifies the sky. Screen payloads are unchanged. Four reprojected source taps are checked through the shared scene. The key uses a stable strongest-lamp choice rather than a new random lamp sample. A raw R32 image carries four local rejection values; the temporal filter still validates primary depth, normal, roughness and identity independently per tap. There is no global scene-change reset, and spatial light is not fed into history.

## Cost and memory

Three short paired card turns on native Vulkan with hardware rays, no window or sound. Every process warms 48 frames and records 24 single-frame GPU timestamps. Order is Screen/Scene, Scene/Screen, Screen/Scene. The same executable selects both modes. All timed scene runs have zero waiting ray models. Values are medians of the three run medians; paired costs are medians of the paired differences. These are rough shared-machine pass costs, not isolated speedups or frame-rate promises.

| Scene | Size | All reflection passes Screen / Scene | Whole frame Screen / Scene | Paired frame cost |
|---|---|---:|---:|---:|
| Door | 1280 x 720 | 0.3512 / 0.4992 ms | 0.5450 / 0.6957 ms | 0.1513 ms |
| Door | 2560 x 1440 | 1.2585 / 1.5631 ms | 1.7868 / 2.0763 ms | 0.2997 ms |
| Floor | 1280 x 720 | 0.3062 / 0.4526 ms | 0.5409 / 0.6810 ms | 0.1472 ms |
| Floor | 2560 x 1440 | 1.1484 / 1.5729 ms | 1.8124 / 2.2273 ms | 0.4352 ms |

Nominal private reflection images are 23 bytes per drawn pixel for High Screen and 24 for High Scene, before allocation reuse. The extra byte is one raw half-resolution R32 image, not another history. In these runs it reuses the later R32 spatial-weight allocation: total renderer frame allocation is identical, 155,185,760 bytes at 720p and 412,312,160 at 1440p. Low remains four bytes per drawn pixel before reuse and never joins rays.

The shared ray scene is a separate cost when no other feature uses it. Its bound buffers and material arrays total 79,140,616 bytes in this deliberately broad gallery-loaded fixture, independent of resolution. This excludes hardware BVH/scratch allocations, other ray work buffers, CPU trees, renderer models and source images. It is not a complete process memory figure or a fixed cost for every game. Existing ray users share these allocations. Cold uploads, CPU tree construction and first-use pipeline compilation were not timed.

## Pictures and the edge transition

All captures are 1280 x 720. The full lossless PNG files were measured before producing these JPEG previews at the original dimensions; previews total about 1 MB. The independent reference uses `paths.Traced`, 256 accumulated paths per pixel and eight bounces, with identical models and camera poses. It retains visible grain and is not a proven converged solution. The wet street has an explicit gentle slope and a fixed night exposure shared by all three methods.

| Scene | Screen alone | Screen and rays | Path reference |
|---|---|---|---|
| Unseen signs in wet ground | ![Screen](mirrors-rays-pictures/street-screen.jpg) | ![Scene](mirrors-rays-pictures/street-scene.jpg) | ![Reference](mirrors-rays-pictures/street-truth.jpg) |
| Wall and lamps behind the camera | ![Screen](mirrors-rays-pictures/ball-screen.jpg) | ![Scene](mirrors-rays-pictures/ball-scene.jpg) | ![Reference](mirrors-rays-pictures/ball-truth.jpg) |
| Unseen moving object | ![Screen](mirrors-rays-pictures/walker-screen.jpg) | ![Scene](mirrors-rays-pictures/walker-scene.jpg) | ![Reference](mirrors-rays-pictures/walker-truth.jpg) |

Mean linearized display light in the fixed street ROI is Screen/Scene/Reference 0.00175 / 0.04222 / 0.04879. In the ball ROI it is 0.00487 / 0.02283 / 0.02802. The moving green object's measured excess is 0 / 0.000582 / 0.000730. These whole-ROI figures include the underlying lighting method's omissions; Basic has no room-wide bounced-light solution.

The camera then turns slowly. The green source leaves the picture between frames 56 and 57 while its reflection stays in the ball. Six consecutive frames, with a separately frozen reference for each:

| Frame | Screen alone | Screen and rays | Path reference |
|---|---|---|---|
| 53 | ![Screen](mirrors-rays-pictures/edge-53-screen.jpg) | ![Scene](mirrors-rays-pictures/edge-53-scene.jpg) | ![Reference](mirrors-rays-pictures/edge-53-truth.jpg) |
| 54 | ![Screen](mirrors-rays-pictures/edge-54-screen.jpg) | ![Scene](mirrors-rays-pictures/edge-54-scene.jpg) | ![Reference](mirrors-rays-pictures/edge-54-truth.jpg) |
| 55 | ![Screen](mirrors-rays-pictures/edge-55-screen.jpg) | ![Scene](mirrors-rays-pictures/edge-55-scene.jpg) | ![Reference](mirrors-rays-pictures/edge-55-truth.jpg) |
| 56 | ![Screen](mirrors-rays-pictures/edge-56-screen.jpg) | ![Scene](mirrors-rays-pictures/edge-56-scene.jpg) | ![Reference](mirrors-rays-pictures/edge-56-truth.jpg) |
| 57 | ![Screen](mirrors-rays-pictures/edge-57-screen.jpg) | ![Scene](mirrors-rays-pictures/edge-57-scene.jpg) | ![Reference](mirrors-rays-pictures/edge-57-truth.jpg) |
| 58 | ![Screen](mirrors-rays-pictures/edge-58-screen.jpg) | ![Scene](mirrors-rays-pictures/edge-58-scene.jpg) | ![Reference](mirrors-rays-pictures/edge-58-truth.jpg) |

Reflected green excess in Scene changes 0.004596 to 0.004481: the largest adjacent step is 1.30%, and total drift is 2.5%. Its horizontal weighted width changes 7.77 to 7.72 pixels, and vertical width 31.40 to 31.51. Screen alone falls from 0.000297 to zero. The measured circle follows the projected ball approximately; the same mask and linearized PNG data are used for each method.

The transition is continuous, but the result is not radiometrically exact: Scene's green excess is 24 to 29% above the path reference, with an edge about 8 to 9% wider horizontally. This known bias is retained, not calibrated away. The truncated GGX proposal, half-resolution reconstruction, screen estimator and single secondary lighting estimate remain approximations.

An ordinary gallery materials scene also draws with Basic and both Dynamic tiers, without renderer problems:

| Screen with Basic | Scene with Basic | Scene with Dynamic High | Scene with Dynamic Medium |
|---|---|---|---|
| ![Screen](mirrors-rays-pictures/ordinary-screen.jpg) | ![Basic](mirrors-rays-pictures/ordinary-scene.jpg) | ![High](mirrors-rays-pictures/ordinary-dynamic-high.jpg) | ![Medium](mirrors-rays-pictures/ordinary-dynamic-medium.jpg) |

## Checks and reproducibility

All 132 saved default High screen RGB and coverage PFMs remain byte-identical across the door, bulb and rippled floor. The setting/device matrix covers twelve combinations of storage limit, source mode and quality; no-adapter fallback is explicit. Scene bindings use 15 sampled textures, six read buffers, three write textures, one write buffer and four uniform blocks. The separate temporal variant uses twelve sampled textures and four writes. WGSL translates, including portable atomic lost counters. Browser execution was pending at this desktop handover; the later proof is linked above.

Native controls: 43 pass. They include all 524,288 screen coordinate/HDR pairs, 65,536 signed scene/sky/light/strength cases, stable and changed scene/sky history, mixed rejection, primary identity rejection, conservation, Dynamic ownership and Low. Scene-key luminance error is at most 1.35% in the codec fixture. The real hidden-source test records three strong bright-source invalidations in three stable frames and 36 in nine moving frames. Its inspection layer explicitly extends raw-image lifetimes so it cannot accidentally read a later allocation reuse.

Six deliberate breakages are caught: scene payload kind, scene temporal reactivity, actual scene-source validation, retained ray-state persistence, borrowed-field view reset and the hidden-camera fixture invariant. The first attempted geometry mutation was refused as unreachable code; the reported fault instead compiles and suppresses validation through a uniform. Sources and generated payloads are restored after every attempt. Stale kept ray handles fail `room`, disable `works` and name the ownership problem in `problems`.

Changed-package tests pass: Lens 55, Rays 56, Light/Render 230, Platform/WebGPU 183, Paths/RaysCheck 63, LensCheck 21. Corrected fixture assertions were rechecked with their narrow tests. Six Linux-only platform tests are skipped on Windows. Public API documentation is regenerated. Full repository verification remains pending CI.

```text
blood build lens_check.sheen.main -o .scratch/mirrors/capture.exe
blood build lens_check.sheen_sanity.main -o .scratch/mirrors/controls.exe
.scratch/mirrors/controls.exe
.scratch/mirrors/capture.exe street jitter OUT/street/scene 42 35 1280 720 beauty high scene basic
.scratch/mirrors/capture.exe street jitter OUT/street/screen 42 35 1280 720 beauty high screen basic
.scratch/mirrors/capture.exe street moving OUT/street/truth 1 35 1280 720 beauty high truth basic
.scratch/mirrors/capture.exe edge jitter OUT/edge/scene 62 56 1280 720 beauty high scene basic
.scratch/mirrors/capture.exe edge moving OUT/edge/truth 1 53 1280 720 beauty high truth basic
node examples/lens_check/sheen_hidden.mjs OUT
python examples/lens_check/sheen_faults.py --fault scene-codec scene-local scene-geometry kept-rays borrowed-field hidden-fixture --out OUT/faults
```

Repeat the frozen edge reference for 54 through 58, and use ball, walker and materials for the other pictures. Run `sheen_time.py` through the shared card runner with the same `--before` and `--after` binary, `--after-source scene`, and rounds 0, 1, 2. Never infer timing from a picture run.

Remaining limits: tiny lights still sparkle; one dominant witness cannot describe every contribution. Only the strongest lamp gets a stable visibility check in the source key, so changes to weaker shadowed lamps may take new samples to appear. Scene material arrays and the secondary lighting model can differ from raster shading, especially in complex rooms. Baseline devices deliberately keep Screen. Browser selection, byte-size guards, software-ray execution there and loss recovery are not part of this desktop handover.
