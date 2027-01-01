# Low-memory screen reflections

PASS for the cheap setting; the optional scene-ray adapter is the next piece.

Base `59321f50810cffcff7deff936acd851676d079f60ba7a0e213a10f8f7701e4bd`. [Data](mirrors-low.json) records binary hashes, all three timing turns, the saved raw-reference comparisons and the actual browser proof.

A player chooses:

```blood
lens.Camera.set_player(lens.Player { reflection_quality: .Low })
```

High stays the default. `Player.reflections` can also disable the effect or select screen reflections. `ScreenAndRays` behaves as Screen without the optional adapter; Low never uses scene rays.

| Quality | Reflection images per drawn pixel | What stays between frames |
|---|---:|---|
| Low | 4 bytes, before allocation reuse | No reflection history, moments, guides or witnesses |
| High | 23 bytes, before allocation reuse | Validated linear incident light, guides, moments and a local source witness |

Both still use the renderer's existing previous picture for the screen search. These numbers concern private reflection images, not that shared antialiasing picture. They scale with drawn resolution before temporal upscaling. Turning reflections off makes no reflection image.

Low uses the identical GGX screen search and a symmetric 3 x 3 linear spatial exchange. Depth, normal, effective roughness and identity stop exchange across surfaces. Symmetric coefficients preserve total light without a second degree pass. There is no feedback from the spatial output, and no temporal reflection trail. The accepted Dynamic roughness handover is unchanged.

## Cost

Three paired card turns, alongside other work, with 48 warmup frames and 24 native Vulkan GPU timestamps per scene, resolution and quality. Order is High/Low, Low/High, High/Low. A single executable selects quality by its final argument. Values below are medians of the three run medians; savings are the median of paired frame differences. They need not subtract exactly.

| Scene | Size | All reflection passes High / Low | Whole frame High / Low | Paired frame saving |
|---|---|---:|---:|---:|
| Door | 1280 x 720 | 0.3482 / 0.1229 ms | 0.5441 / 0.3195 ms | 0.2238 ms |
| Floor | 1280 x 720 | 0.3036 / 0.1106 ms | 0.5402 / 0.3584 ms | 0.1801 ms |
| Door | 2560 x 1440 | 1.2600 / 0.4495 ms | 1.7797 / 0.9552 ms | 0.8318 ms |
| Floor | 2560 x 1440 | 1.1423 / 0.3779 ms | 1.8067 / 1.0184 ms | 0.7718 ms |

Actual total renderer allocation is 155,185,760 / 139,518,560 bytes at 720p and 412,312,160 / 349,643,360 at 1440p, High / Low. Low saves 15,667,200 bytes at 720p and 62,668,800 at 1440p in this fixture, 17 bytes per drawn pixel after reuse. These are total frame allocations, excluding models and source images. Timings are rough shared-machine costs, not isolated speedups.

## Quality and checks

High is byte-identical across all 132 saved RGB and coverage PFMs of the door, bulb and rippled-floor captures, 22 moments each. Moving the common search into a shared header changed none of those results.

Against the same kept raw-pass references at eight frozen moments, Low mean light / reference is 0.9975 for the door, 1.2210 for the tiny bulb and 1.0028 for the floor. RGB L1 is 0.4051, 1.7291 and 0.4667. Small bright sources are much noisier without history; eight moments are not enough to call the bulb's 22% excess a persistent bias. This is a memory and speed option, not equal image quality. The reference shares the screen search's own omissions and bias.

Native controls: all 35 pass, including four new cheap-filter controls. A 10-unit impulse stores 10.001953 after half rounding; identity, sharp and depth-step boundaries leak no light. Deliberately breaking symmetric exchange and identity rejection is detected. The allocation/preparation test covers Off, Screen and ScreenAndRays with Low. Basic, Dynamic High and Dynamic Medium each draw the cheap path with no GPU checker or validation messages and no private reflection histories. Lens package: all 52 tests passed. WebGPU and lens-example packages: all 30 tests passed, including the default broad sheen and combined light/antialiasing comparisons.

The actual fresh muted Edge proof uses default limits (four storage textures, 32 colour bytes, eight storage buffers) and no optional features. Full, full-core and baseline render and recover from device loss. Baseline and full-core output are byte-identical at frames 12, 24 and 36. This is desktop browser emulation, not a physical phone. The delivery registry contains all 63 reachable entries, including the two new cheap shaders; the first stale-registry proof correctly rejected a missing entry.

Full repository verification remains for CI. Scene-ray shading, its borrowed Dynamic field and its source-change behavior are outside this handover.
