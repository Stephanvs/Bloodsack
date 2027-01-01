# Screen-reflection sheen

PASS for the sheen handover. The small bulb remains noisy. Off-screen ray fallback is the next, separate piece.

Branch `feature/swarm-1-mirrors`, based on `236dbe390ec1f3051f8a8c3c606e55b6558f8dc9a31c3b5bd42a529af80e6b52`.
The handover commit identifies the implementation; [the data](mirrors-sheen.json) records the immutable binary hashes and timing samples.

**Enable it by default:** it restores most of the light that the old filter discarded, clears changed reflections locally, and adds about 0.22 to 0.24 ms at 720p in these scenes. Its remaining cost is memory and visible noise around very small bright sources, so this is a brightness fix with a partial stability gain, not a claim that reflection noise is solved.

No game changes are required. The existing `lens.Film` and `Look.reflections` select it. At zero, its passes and histories are absent.

## What changed

The screen search still casts one stochastic ray per half-resolution texel per frame. Its GGX sampling, shortened lobe tail, screen march, weight and light caps, and screen-edge fade are unchanged. A missing dispatch-edge guard now prevents excess threads in partial tiles from touching the raw outputs.

The old filter squeezed bright samples before averaging and clipped history to a noisy neighbourhood every frame. This lost most of the sheen of a rare bright source. The new filter keeps incident RGB and coverage linear. The current surface's coloured response remains outside filtering, in the unchanged `reflect_fs`.

Each history tap must match surface identity, normal, roughness and expected previous depth before it contributes. Half-resolution reprojection uses the full pixel that the ray actually represents, including the previous and current jitter. Moments describe luminance and its square. Explicit nearest-even half rounding avoids the backend's downward storage conversion. A symmetric spatial exchange conserves both light and coverage across the filter's edges. Spatial results are not fed back, so they do not spread farther each frame.

The strongest remembered incident sample supplies a local witness: a screen position, source luminance and strength. One incident-light read checks it in the next frame, without a ray. Motion at the hit carries its screen position forward. A changed hit shortens only the affected history. There is no global reset when another object or lamp changes.

The history has four storage outputs, within WebGPU's core limit. R32 and RGBA32 metadata use whole-texel samplers and need no optional float32 filtering. New programs are in the loading inventory. Native DXIL/SPIR-V and WGSL outputs are generated together; 34 existing native payloads outside the raw search and mirror history remain byte-identical.

## Pictures and error

Each row below averages eight frozen moments: 11, 30, 31, 32, 33, 34, 35 and 59 of a 72-frame camera path. A reference is the mean of 1,024 samples of the **same raw screen pass**, frozen at that moment after 48 warm-up frames. It does not reveal the screen search's shared bias or prove physical correctness. The reference includes the candidate's existing prior-picture feedback; changing the filter changed the midpoint raw reference by 0.01% RGB L1 for the door, 0.003% for the bulb and 0.72% for the rippled floor.

Captures are 320 by 180 with antialiasing off, fixed exposure, no glow and no sharpening. Reflection textures are 160 by 90. A texture is pinned with `Renderer.show` before it is read back, to prevent transient allocation reuse. The six consecutive moments provide five temporal differences. Flicker is the RMS difference of consecutive luminance errors after subtracting their respective frozen references, in screen coordinates. It includes edge motion and is not motion-compensated.

| Scene | Relative RGB L1 before / after | Mean light / reference before / after | Consecutive error-change RMS before / after |
|---|---:|---:|---:|
| Bright doors, four rough floors | 0.52876 / 0.11792 | 0.59038 / 1.00672 | 0.04752 / 0.03178 |
| Tiny bulbs, four rough floors | 0.96968 / 0.89593 | 0.10306 / 0.82943 | 0.02792 / 0.03631 |
| Rippled gallery floor | 0.46310 / 0.34585 | 0.91870 / 1.00051 | 0.01981 / 0.01953 |

The columns of each picture are before, after, and the long raw-pass average. They show incident light, before the surface response and film.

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

## Rough GPU cost and memory

Three short `card.py` turns, with other work continuing as requested. Each process warms 48 frames and records 24 single-frame native Vulkan GPU timestamps. Both scenes and resolutions are repeated in each turn. The order is before/after, after/before, before/after. The table is the median of the three per-run medians, on an RTX 3090. No wall time from image capture is used. Values are rough and do not replace a later quiet comparison of all pieces.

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

## Verification and reproduction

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
