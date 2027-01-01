# Sea and pool optics, and the shore

PASS for the accepted native optics and shore. The original 0.8 ms sea target is missed: the 1440p half-sea draw is 0.851968 ms median; the busier beach is 1.000960 ms. These are shared-machine measurements, with all ranges retained below. This checkpoint does not include sea buoyancy or browser proof. Full repository verification remains pending CI.

Code revision `739bad4218f579ed253eb6dbc71070f3d0e3886db05cb089cf5054d58fd9ca2e`, based on `184e4e3b85a7f188a9a9bdd5eeeacf5778cfc8f5e137f98f8000bfab308c3297`, branch `feature/swarm-1-sea`. [Raw samples, binary and source hashes](sea-optics.json).

## Cost on Blood 0.0.30

Three separately acquired and released card turns, on owned Vulkan. Every view is 2560 x 1440. Each interval warms eight pictures, then retains sixteen GPU timestamp samples. A sample is one rendered picture; readback and PNG encoding are outside the timestamp groups. Each turn runs half-sea, beach, then the paired pool intervals. Pool order is before/after, after/before, before/after. No fixed step runs in the measured pool intervals. Five-second total CPU samples before the turns are 64.92%, 52.65%, 53.56%; these are rough costs on a shared machine, not isolated maximum-time guarantees.

| Work | Samples | Median, ms | Full range, ms |
|---|---:|---:|---:|
| Half-sea: surface, infinite horizon, wet shore and two HDR copies | 48 | 0.851968 | 0.805888 to 1.459200 |
| Half-sea: preceding opaque colour/depth copy | 48 | 0.085504 | 0.076800 to 0.096256 |
| Beach: surface, horizon, wet shore and two HDR copies | 48 | 1.000960 | 0.990208 to 1.515520 |
| Beach: preceding opaque colour/depth copy | 48 | 0.077824 | 0.076800 to 0.084992 |
| Pool alone: transparent interval, screen search compiled out | 48 | 0.084992 | 0.075776 to 0.088064 |
| Pool alone: same interval, screen search enabled | 48 | 0.089088 | 0.086016 to 0.091136 |

Per-turn half-sea medians are 0.852992, 0.849920, 0.851456 ms; beach medians are 1.004032, 0.996864, 0.996864 ms. Adding each picture's preceding copy gives half-sea median 0.936960 ms, range 0.884736 to 1.546240, and beach median 1.078272 ms, range 1.067008 to 1.594368. The sea group includes wave and normal evaluation, shared lighting and transmission, the bounded reflection search, contact foam, the fullscreen wet/horizon pass and both HDR copies. It is not a measurement of screen search alone.

The pool's paired interval-median increases are 0.004096, 0.003072, 0.012288 ms: median 0.004096 ms, full range 0.003072 to 0.012288. This compares the same 0.0.30 code with only `WATER_SCREEN` compiled out or enabled. The ordinary example's separate glass pane is omitted from this scene; its pool, pour, opaque props and settled crate remain. Both versions use the unchanged pool material. This view gives only a small search cost; it is not a bound for every pool camera. Run `liquid_check.main -- optics-cost vulkan` for the enabled interval.

The earlier [surface checkpoint](sea-surface.md) retains its 0.0.27 timings separately. Its median is not subtracted from this 0.0.30 result.

## Accepted shore

A game lends `liquid.show_sea(w.sea)` under `liquid.Show`. Default coastal absorption hides a bed about eight metres below mean water; `clearness: 4.0` scales the distance to about 32 metres with the default matter. Pool defaults and the gameplay waves are unchanged. The shared helper handles sun, lamps, sky, reflection, absorption, scattering, refraction and camera air for both pools and sea.

![Accepted noon shore, rigid crate and green skinned prop](sea-optics-pictures/beach-noon.png)

![Accepted night shore and fire path](sea-optics-pictures/beach-night.png)

These are secondary shore witnesses made from a private copy of Last light, not the unchanged plate-only comparison. Besides replacing the water plate, they extend the seabed: a 128-square, one-metre grid centred on the island, the original inner heights, an outward quadratic fall beyond radius 13.5 m, and a floor at -8.75 m under a -0.75 m sea. They add a rigid crate and a green skinned prop. The earlier surface pictures keep the supplied world's original bed. Ending a shallow bed at a hard edge cannot demonstrate deep coastal absorption.

Wetness shades the visible opaque depth and position in one fullscreen pass. It has no depth attachment and writes no fragment depth. The infinite mean plane checks opaque depth explicitly; the nearby sea keeps hardware depth testing. At silhouettes the normal uses the nearer same-surface neighbour. Its sign faces the camera: testing its Y sign had flipped almost vertical crate normals and made the visible grain.

A moving camera sequence keeps both wet faces smooth while the green model bends. Across 24 captured frames, two fixed interior patches retain 77,184 channel readings, with zero isolated channel jumps over 20/255; the largest deviation from four direct neighbours is 1.25/255. That checks grain in these face interiors, not all possible camera or silhouette motion.

![End of the camera and bending-model sequence](sea-optics-pictures/camera-and-bend.png)

The foam is a narrow broken depth contour, with two weaker bands rather than a filled shallow zone. Waves move it over sand and contacts; wind scales its strength. The bright edge was doubled after the first shore review. It does not enter collision or change the wave height.

## Reflection and correctness

The screen search takes at most nineteen growing steps and four refinements, reaching 56 m on sea and 20 m on pools. Trust fades at picture edges, long range, roughness, grazing directions, large thickness residuals, opaque silhouettes and unsupported neighbouring depth samples. The current opaque HDR and depth copies are its only scene source; misses keep the existing sky reflection. No history or GPU answer enters gameplay. A few small cut patches remain in the accepted near-water picture; objects outside the picture cannot appear in this screen reflection.

Actual Direct3D 12 and owned Vulkan probes on 0.0.30 agree: two separate coloured reflected boxes have trust 1, and two empty rays have trust 0. The dominant red and blue source channels are 15185.7 and 14952.07 in the probe's linear radiance. All 64 sampled opaque front-face normals point toward the camera. Restoring the old Y-sign orientation fails with only 48/64 correct; replacing the actual depth input with a blank texture fails the hit and normal witnesses. Removing clearness scaling fails the coastal-default CPU test. Source bytes are restored after each control.

Both native backends again pass 504 wave samples each, including ten-hour time and 20 km origins: height and slope differences are zero, maximum unresolved-energy difference 4.656613e-10. Empty liquid keeps identical pass lists and all 38,400 pixels on each backend.

Liquid's 44 tests pass (16 executed, 28 reused verdicts); all four example tests and twelve WebGPU tests execute and pass. The WebGPU package checks every program in the renderer-plus-sea preparation inventory for usable WGSL and runs an actual 160 x 90 offscreen sea draw. The preceding [WGSL correction](sea-surface.md#correctness-and-preparation) includes its deliberate stored-refusal control. API documentation is regenerated.

The basic native WebGPU sea draws through these final generated shaders. Adding `air.Outdoors` to the real optical witness exposes a separate existing native WebGPU binding failure: `fog_light_cs` group 0 binding 2 expects a filterable float texture while receiving `Depth32Float`. Complete atmosphere integration and browser Outdoors are separate work. Browser baseline and ordinary-device sea proof remain to follow buoyancy. There are no breaking waves, underwater views, wakes or rivers in this stage.
