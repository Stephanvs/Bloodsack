# Screen-reflection sheen

PASS for the combined sheen, packing and ownership handover. All requested example tests and the baseline WebGPU device pass. The small bulb remains noisy, and packed native temporal-AA pictures narrowly miss the strict pixel tolerance documented below. Off-screen rays remain a separate piece.

Branch `feature/swarm-1-mirrors`, combined on joined base `e49663ce093afde1053a2141926af31391e507f7d6db7a6d3a00ac9b6288c20b`. Original sheen measurements used base `236dbe390ec1f3051f8a8c3c606e55b6558f8dc9a31c3b5bd42a529af80e6b52`; the Dynamic three-way comparison used `31d61c1f`.
The handover commit identifies the implementation; [the data](mirrors-sheen.json) records the immutable binary hashes and timing samples.

**Enable it by default:** it restores most of the light that the old filter discarded, clears changed reflections locally, and adds roughly 0.20 to 0.25 ms at 720p in these scenes. Its remaining cost is memory and visible noise around very small bright sources, so this is a brightness fix with a partial stability gain, not a claim that reflection noise is solved.

No game changes are required. The existing `lens.Film` and `Look.reflections` select it. At zero, its passes and histories are absent.

## What changed

The screen search still casts one stochastic ray per half-resolution texel per frame. Its GGX sampling, shortened lobe tail, screen march, weight and light caps, and screen-edge fade are unchanged. A missing dispatch-edge guard now prevents excess threads in partial tiles from touching the raw outputs.

The old filter squeezed bright samples before averaging and clipped history to a noisy neighbourhood every frame. This lost most of the sheen of a rare bright source. The new filter keeps incident RGB and coverage linear. The current surface's coloured response remains outside filtering, in `reflect_fs`. When `light.Dynamic` supplies indirect reflection light, screen ownership fades from one to zero over effective roughness 0.3 to 0.5. Dynamic owns rougher surfaces. Without that provider, screen ownership is unchanged.

Each history tap must match surface identity, normal, roughness and expected previous depth before it contributes. Half-resolution reprojection uses the full pixel that the ray actually represents, including the previous and current jitter. Moments describe luminance and its square. Explicit nearest-even half rounding avoids the backend's downward storage conversion. A symmetric spatial exchange conserves both light and coverage across the filter's edges. Spatial results are not fed back, so they do not spread farther each frame.

The strongest remembered incident sample supplies a local witness: a screen position, source luminance and strength. One incident-light read checks it in the next frame, without a ray. Motion at the hit carries its screen position forward. A changed hit shortens only the affected history. There is no global reset when another object or lamp changes.

The history has four storage outputs, within WebGPU's core limit. All hit and witness metadata now uses RGBA16 storage. Numeric WGSL inputs use sampler-free texel loads, including R32 degree data, so no optional float32 filtering is required. New programs are in the loading inventory. Native DXIL/SPIR-V and WGSL outputs are generated together. The original sheen left 34 native payloads outside search and history byte-identical; this combined version also changes the compositor to hand rough light to Dynamic.

## Pictures and error

Each row below averages eight frozen moments: 11, 30, 31, 32, 33, 34, 35 and 59 of a 72-frame camera path. A reference is the mean of 1,024 samples of the **same raw screen pass**, frozen at that moment after 48 warm-up frames. It does not reveal the screen search's shared bias or prove physical correctness. The reference includes the candidate's existing prior-picture feedback; changing the filter changed the midpoint raw reference by 0.01% RGB L1 for the door, 0.003% for the bulb and 0.72% for the rippled floor.

Captures are 320 by 180 with antialiasing off, fixed exposure, no glow and no sharpening. Reflection textures are 160 by 90. A texture is pinned with `Renderer.show` before it is read back, to prevent transient allocation reuse. The six consecutive moments provide five temporal differences. Flicker is the RMS difference of consecutive luminance errors after subtracting their respective frozen references, in screen coordinates. It includes edge motion and is not motion-compensated.

| Scene | Relative RGB L1 before / after | Mean light / reference before / after | Consecutive error-change RMS before / after |
|---|---:|---:|---:|
| Bright doors, four rough floors | 0.52876 / 0.11792 | 0.59038 / 1.00672 | 0.04752 / 0.03178 |
| Tiny bulbs, four rough floors | 0.96968 / 0.89593 | 0.10306 / 0.82943 | 0.02792 / 0.03631 |
| Rippled gallery floor | 0.46310 / 0.34585 | 0.91870 / 1.00051 | 0.01981 / 0.01953 |

The columns of each picture are before, after, and the long raw-pass average. They show incident light, before the surface response and film. These pictures show the unpacked sheen; the packed rerun preserves their measured quality as listed in the packing section.

![Door sheen](mirrors/door.png)

![Bulb sheen](mirrors/bulb.png)

![Rippled floor](mirrors/floor.png)

The first candidate improved static brightness but left long trails after a source disappeared. The one additional attempt replaced statistical neighbourhood rejection with the local reflected-hit witness. No further filter tuning followed.

## Unrelated movement and changed light

The existing rippled floor gets a keyed walking box and a keyed orange, rotating emitter whose brightness changes every six frames. Six frozen references, moments 30 through 35, use 1,024 samples each. A fixed distant region is the left quarter of the lower half of the reflection texture. It lies away from the walker and the fire; the same region and frames are used with and without them.

| Camera | Distant-region error-change RMS without animation | With walker and fire |
|---|---:|---:|
| Moving | 0.0350963246 | 0.0350963288 |
| Still | 0.0056457670 | 0.0056457672 |

Locality holds. Whole-picture error also improves with animation: moving-camera RGB L1 is 0.50105 to 0.38479; still-camera error is 0.43626 to 0.21720. Absolute whole-picture flicker increases, from 0.02121 to 0.02298 with the moving camera and 0.00882 to 0.01005 with the still one. Restored fire energy and residual sampling noise both contribute. This does not claim that a moving reflected object is fully stable.

Six consecutive frames, top to bottom, with before / after / truth in columns:

![Moving floor with walker and flickering fire, frames 30 to 35](mirrors/floor-motion.png)

When the hall emitters disappear at frame 36, the source picture reaches screen rays one frame later. At frame 37 the door's total incident luminance falls from 2336.56 to 5.45, and the bulb's from 69.46 to 3.03. The frozen dark reference is 2.07 in both. The controlled zero-source case discards its history completely, while a quiet dark *sample* of an unchanged bright source keeps history. The reference latency of screen rays remains one frame.

### Would a player prefer the bulb?

Yes, with the normal temporal antialiasing: the reflection is plainly present and has the source's shape instead of almost disappearing. The rougher strips still shimmer visibly, and a player particularly sensitive to glints may prefer the old darkness; do not describe the result as flicker-free.

This judgement used six consecutive 1280 by 720 beauty frames, with temporal AA and also without it. The following are unscaled crops from the two middle roughness strips, before on the left and after on the right, frames 30 through 35 from top to bottom. They expose the remaining change in the bright clusters at native pixel scale.

![Bulb, six native-scale crops with temporal AA](mirrors/bulb-motion.png)

## Packed GPU cost and memory

These are the current measurements. Three short `card.py` turns ran beside other work, at the coordinator's direction, with no quiet interval. Each process warms 48 frames and records 24 native Vulkan GPU timestamps. Both scenes and resolutions repeat in each turn, with before/after, after/before, before/after order. The control is the preserved pre-sheen binary; the final packed binary uses joined base `e49663ce` plus this change. Binary hashes and all samples are in [mirrors-packed-times.json](mirrors-packed-times.json). The scenes have no Dynamic provider.

Pass totals and whole-frame columns are medians of the three per-run medians. Increase is instead the median of the three paired after-minus-before values; its range exposes interference. These summaries need not subtract to the same value. In particular, the floor at 1440p has one slow control run and one slow candidate run. Do not treat the negative end of that range as a speedup.

| Scene | Size | Reflection passes before / packed | Whole frame before / packed | Paired whole-frame increase, median (range) |
|---|---|---:|---:|---:|
| Door | 1280 x 720 | 0.0993 / 0.3492 ms | 0.2798 / 0.5464 ms | 0.2448 ms (0.2173 to 0.2710) |
| Floor | 1280 x 720 | 0.0901 / 0.2898 ms | 0.3208 / 0.5203 ms | 0.1994 ms (0.1733 to 0.2065) |
| Door | 2560 x 1440 | 0.4137 / 1.2595 ms | 0.9384 / 1.7850 ms | 0.8466 ms (0.7934 to 0.9291) |
| Floor | 2560 x 1440 | 0.3476 / 1.0947 ms | 1.0109 / 1.7844 ms | 0.7212 ms (-0.2126 to 1.0631) |

| Size | Renderer memory before | Packed | Added |
|---|---:|---:|---:|
| 1280 x 720 | 141,361,760 bytes | 155,185,760 bytes | 13,824,000 bytes |
| 2560 x 1440 | 357,016,160 bytes | 412,312,160 bytes | 55,296,000 bytes |

Actual allocation increase is now 15 bytes per full-resolution pixel, versus 21 before packing. Reflection images listed alone use 23 bytes per full pixel versus 6 before sheen. Allocator reuse accounts for the difference. Packing saves 5,529,600 bytes at 720p and 22,118,400 bytes at 1440p relative to the unpacked candidate. No scene copy or second light field is created.

## Rough GPU cost and memory before packing

Three short `card.py` turns, with other work continuing as requested. Each process warms 48 frames and records 24 single-frame native Vulkan GPU timestamps. Both scenes and resolutions are repeated in each turn. The order is before/after, after/before, before/after. This earlier, unpacked table is the median of the three per-run medians, on an RTX 3090. No wall time from image capture is used. Values are rough and do not replace a later quiet comparison of all pieces.

| Scene | Size | All reflection passes before / after | Whole frame before / after | Whole-frame increase |
|---|---|---:|---:|---:|
| Door | 1280 x 720 | 0.1034 / 0.3487 ms | 0.2987 / 0.5423 ms | 0.2436 ms |
| Floor | 1280 x 720 | 0.0891 / 0.2995 ms | 0.3162 / 0.5399 ms | 0.2236 ms |
| Door | 2560 x 1440 | 0.4116 / 1.2483 ms | 0.9364 / 1.7738 ms | 0.8374 ms |
| Floor | 2560 x 1440 | 0.3446 / 1.1520 ms | 1.0092 / 1.8180 ms | 0.8088 ms |

The 720p target, at most 0.5 ms more, is met. Search itself changes little; most added time is the history and spatial filter.

| Size | Renderer memory before | After | Added |
|---|---:|---:|---:|
| 1280 x 720 | 141,361,760 bytes | 160,715,360 bytes | 19,353,600 bytes |
| 2560 x 1440 | 357,016,160 bytes | 434,430,560 bytes | 77,414,400 bytes |

These are actual `Renderer.memory()` allocations, including the core frame and shared far sun maps, excluding models, source images and other layers. The allocator reuses transient textures. Listed separately, reflection images occupy 29 bytes per full-resolution pixel versus 6 before; allocation reuse makes this fixture's measured increase 21 bytes per pixel. Histories and witnesses belong to each view. No duplicate scene or light field is created. The added memory can make very high supersampling fall back earlier on a small card.

## Dynamic ownership and brightness

The existing `light_check.floor()` has effective roughness 0.6 on its flat boards. Dynamic already blends to its smoothed rough reflection over 0.3 to 0.5. Replacing that with the newly bright one-sample screen estimate raised walking unrest to about 3 display steps. Screen ownership now fades out over that same interval whenever a layer supplies `World.in_mirrors`. The compositor still adds only `surface_response * share * (screen_light - coverage * prior_light)`. It cannot add two complete estimates of the same light.

These are one offscreen Direct3D12 run per row on the same base. Each uses the existing test's 150 warmup frames, 78 walking frames, 200 still frames, its 21-look moment sequence and 30/160/400-frame cuts. Brightness uses 200 frames at 960 x 640, reduced to 48 x 32, against one kept 1,024-sample, eight-bounce path-traced truth. Exact values, binary hashes and the truth hash are in [mirrors-integration.json](mirrors-integration.json). These are functional results, not timings.

| Tier and provider | Walker / still | Unrest | After cut | Later |
|---|---:|---:|---:|---:|
| High, old Film + Dynamic | 1.00671 | 0.80360 | 2.40098 | 1.61611 |
| High, Dynamic alone | 1.02097 | 0.74928 | 2.88335 | 1.90760 |
| High, new Film + Dynamic | 1.03029 | 0.74585 | 2.96387 | 1.90768 |
| Medium, old Film + Dynamic | 0.94645 | 1.05997 | 5.19770 | 2.90233 |
| Medium, Dynamic alone | 0.96479 | 1.07320 | 5.82716 | 3.12505 |
| Medium, new Film + Dynamic | 0.96786 | 1.06577 | 5.87608 | 3.44658 |

| Tier and provider | Glow / truth | Far floor | Right floor | Under table | Table top | Box side |
|---|---:|---:|---:|---:|---:|---:|
| High, old Film + Dynamic | 0.64232 | 0.58480 | 0.96339 | 0.60649 | 0.68560 | 1.44155 |
| High, Dynamic alone | 0.87923 | 0.87142 | 0.91196 | 0.84508 | 0.97190 | 0.94491 |
| High, new Film + Dynamic | 0.87920 | 0.87330 | 0.91235 | 0.84388 | 0.98261 | 0.93926 |
| Medium, old Film + Dynamic | 0.63349 | 0.60139 | 0.95045 | 0.60951 | 0.65643 | 1.48705 |
| Medium, Dynamic alone | 0.87079 | 0.89531 | 0.89606 | 0.84161 | 0.92156 | 0.96740 |
| Medium, new Film + Dynamic | 0.86577 | 0.89798 | 0.89738 | 0.84293 | 0.92729 | 0.95510 |

The old Film removed light that was already correct. Its darker floor made settling errors, measured in display steps, look smaller. By a decision of the review, only High's cut/later test limits changed, from 2.7/1.85 to 3.1/2.0. Walker and unrest, and all Medium limits, are unchanged. In exchange the same full-Native integration test now requires all six kept-truth brightness ratios within 0.78 to 1.15 in both tiers. The old Film must fail those new brightness checks. Dynamic itself is untouched.

Basic lighting has no room-aware bounced light. In this closed-room fixture its six truth ratios are 0.632, 0.457, 2.112, 1.308, 5.966 and 17.510, with walking unrest 2.504. Preserving screen energy does not make Basic equivalent to Dynamic; those limits belong in the report, not a physical-brightness assertion on Basic.

## Packed metadata and the baseline browser

Two four-channel witnesses now use 8 bytes per half-resolution texel instead of 16. A 62-bit payload uses 19 bits per screen axis and 12 logarithmic bits per luminance, encoded as four base-60,001 digits. Each digit is one exact finite normal half value. The values are opaque: every read is a whole texel or sampler-free WGSL load, never interpolation. No shader 64-bit arithmetic is required. A real encode/store/load/decode test covers all 524,288 axis codes and HDR luminance pairs: maximum grid coordinate error 5.96e-8, maximum relative luminance error 0.2723%. Arbitrary-position error is at most about 0.0039 pixel at 4K. The log range is 2^-24 through 2^16, with a separate zero code.

The temporal pass still has exactly four storage outputs; the raw pass has two. A fresh muted headless Edge device at 390 x 844 points, DPR 2, requests core limits (four storage textures, 32 colour bytes, eight storage buffers) and no optional features. Actual rendering, model loading and device-loss recovery pass. Baseline and full-core output are byte-identical at frames 12, 24 and 36. This is a desktop browser with phone emulation, not a physical phone.

Packing changes a stochastic history. Against matched unpacked native sheen at 1280 x 720, six frames with AA off have only 7 to 59 pixels over 6/255, inside the repository's 0.1% tolerance. With temporal AA, 951 to 1,379 of 921,600 pixels differ by more than 6/255 (0.103 to 0.150%), narrowly outside it. Mean RGBA differences are 0.027 to 0.031 display steps, with isolated large glints. This is not a strict native pixel-parity pass. The original three raw-reference scenes and preserved-energy findings remain the appropriate quality comparison; the final packed rerun on joined base `e49663ce` retains the result: door RGB L1 0.117921, mean/reference 1.006707, error-change RMS 0.031711; bulb 0.896060 / 0.829842 / 0.036328; floor 0.345798 / 1.000477 / 0.019529. [Packing evidence](mirrors-packing.json) includes the strict pixel comparison and final binary hash.

## Verification and reproduction

Final combined gates: all 89 tests of `examples/light_check` and `examples/lens_check` passed (88 in the full run, then the corrected kept-truth fixture's focused rerun); all 28 gallery tests passed, including unchanged stored pictures on both backends. The first scalar-fixture extraction had PFM rows reversed; this affected only the new kept six means, not the measured three-way table. After correction, the old Film failed ten of twelve brightness bounds with no compiler refusals. The final core-device build and recovery proof passed. Its generated probe needed the direct `sack` dependency; the packaging owner fixed that template separately.

The packed codec, missing ownership handover and missing prior-light subtraction were each deliberately broken and caught, with source restored. All 31 real native shader controls passed, including the 14 compositor combinations. Lens/WebGPU package tests passed all 61 selected cases. The preceding sheen gates remain recorded below as historical evidence.


- Lens package: 48 initial passes, with two fixture corrections then passing their focused reruns. One needed the public camera service instead of a private method; the 1 GB resize fixture now uses nine supersamples so each new frame fits alone with the larger reflection allocation, while two do not fit together. All 50 selected cases have passed.
- WebGPU package: 10 tests passed after regenerating its shader registry.
- Native controlled textures: 16 cases passed, covering acceptance, identity, depth, normals, light disappearance, a quiet dark sample, primary motion, previous/current jitter, independent bilinear taps, half rounding, exposure, conservation, and identity/roughness/depth edges.
- Eight deliberately broken variants were caught: identity, depth, jitter, local light rejection, half rounding, conservation, remembered camera jitter and loading inventory. Sources and generated payloads are restored after each variant.
- A 10-unit impulse retained 9.9991455 after spatial filtering and half storage. Cross-identity, sharp and depth-step tests passed without leaking into the dark side.
- All 22 saved reflections-off beauty frames are byte-identical. The disabled plan has none of the new histories. The earlier progress message's count of 23 was a counting error.
- API documentation regenerated. Full verification remains pending CI.

With the pinned toolchain and Slang/DXC configured:

```text
blood run tools/shaders/shaders.blood -- engine/lens
blood build lens_check.sheen.main -o .scratch/mirrors/after.exe
blood build lens_check.sheen_sanity.main -o .scratch/mirrors/controls.exe
.scratch/mirrors/controls.exe
python examples/lens_check/sheen.py capture --binary .scratch/mirrors/after.exe --label after --scene door
python examples/lens_check/sheen.py capture --binary .scratch/mirrors/after.exe --label after --scene door --part truth --count 2
python examples/lens_check/sheen_faults.py --fault identity local-light --out .scratch/mirrors/faults
```

Preserve a binary from the base revision with the same capture fixture as `before.exe`. For a long reference, use `--part truth` with `--start` and `--count` to split the eight moments into short jobs; repeat for `bulb`, `floor`, `floor_walk` and `floor_walk_still`. `sheen.py analyse` reads both revisions and a chosen common truth label. Use the swarm's card runner to invoke `sheen_time.py --before BEFORE --after AFTER --round N --out OUT` for N = 0, 1, 2. It creates no window and no sound.

Remaining limits: screen search still misses off-screen and occluded things; the raw estimator's existing bias remains. Tiny sources still sparkle. A single dominant witness does not describe every source in a rough reflection, and its hit motion is an approximation. The report proves local independence and prompt disappearance for these cases, not absence of all trails or noise in arbitrary scenes. Off-screen rays, their shared bounced lighting, and the street/ball comparisons belong to the next handover.
