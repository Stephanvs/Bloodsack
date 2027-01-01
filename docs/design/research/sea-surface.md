# Open sea: the surface checkpoint

PASS for the accepted native surface pictures and numerical wave kernel. This is the first sea stage, before shared pool optics, screen search, shore foam and floating bodies. [Data and source hashes](sea-surface.json) retain all three timing turns and the deliberate faults. Full repository verification remains pending CI.

A game saves `liquid.Sea { level: 0.0, wind: 6.0 }` and lends `liquid.show_sea(w.sea)` under `liquid.Show`. No pool or simulation is required. `w.sea.height(at, cx.time)` and `slope` use the same twelve gravity waves as drawing, from 2.5 m wavelength up. Shorter ripples are normals only. The gathered scene supplies full-precision picture game time, so pauses and fixed steps agree; phases are reduced in f64 before upload.

The waves have irregular directions, lengths and phases, independent slow groups along and across each train, and gentle crest bends. Both group and bend derivatives enter the shared slope. Two rotated, advected gradient-noise fields add small ripples with broad calm and gusty patches. Unresolved height slopes and ripple energy become roughness. Downward reflected environment directions read the water horizon instead of a dark ground hemisphere.

A snapped nested grid carries nearby height. Its outer vertices collapse onto the next grid to close the joins. Beyond 65,536 m, rays meet an analytic infinite mean plane, so no distant plate edge can appear. This first look already uses the engine's sun, sky, shadows, depth colour, refraction and air haze. The further optics work will share these rules with pools.

## Accepted pictures

The private Last light copy changes only the sea plate into the explicit sea loan. The staging tool selects noon and the listed cameras; the world and terrain remain the supplied game. Eight pictures settle each view. These original 1280 x 720 Direct3D 12 captures have no game or renderer diagnostics. The low and hill views were accepted first; independent wave groups and the reflection-horizon fix were then accepted from 60 m.

| Low eye | Hill | 60 m |
|---|---|---|
| ![Low eye](sea-surface-pictures/shore-noon.png) | ![Hill](sea-surface-pictures/hill-noon.png) | ![High eye](sea-surface-pictures/high-noon.png) |

The next shore staging must show the beach, wet sand and an object meeting the water. These open-water views establish the surface and horizon, not the finished shoreline.

## GPU time so far

Three separately acquired and released card turns on the shared Windows machine. Each turn first samples total CPU for five seconds, then runs the same final optimized binary with the late-sea guard. There are eight warmups and sixteen measured 2560 x 1440 frames per turn, with roughly half the view covered by sea. GPU timestamps enclose the sea's two draws and separately its full-picture colour/depth copy. Readback and encoding lie outside those groups. Other work runs on the machine, and the ranges retain its variation.

| Group | Samples | Median, ms | Range, ms |
|---|---:|---:|---:|
| Sea surface and infinite horizon | 48 | 0.611328 | 0.605184 to 0.921600 |
| Background colour/depth copy | 48 | 0.084992 | 0.084992 to 0.095232 |

Per-turn sea medians are 0.611328, 0.611328, 0.611328 ms. Five-second CPU samples are 86.41%, 72.27%, 64.07%. The 0.8 ms target still has to cover the final optics; this checkpoint is not a final budget claim. Two earlier turns before the CPU readiness guard found sea medians 0.617472 and 0.609280 ms, with a retained busy-machine maximum of 1.558528 ms. They are not mixed into the final table.

![The 1440p timing view, reduced to 1280 x 720 for the report](sea-surface-pictures/half-sea.png)

The report figure is reduced to 1280 x 720; the measured workload remains 2560 x 1440.

## Correctness and preparation

On both Direct3D 12 and Vulkan, 504 actual GPU samples agree with CPU heights and slopes exactly in this run; the largest unresolved-energy difference is 4.656613e-10. Queries cover four times including ten hours, zero and 20 km origins, 63 offsets and multiple filter widths. The tolerance is 0.2 mm in height, 0.002 in slope and 0.00001 in energy. Changing the actual GPU level upload by 1 cm exits 1 with a 0.010000065 m height error. No card result enters the world.

Liquid's 43 tests, Render's 178 tests and all four liquid example tests pass. Six source mutations are caught: f32 time loss, missing group derivative, missing crest-bend derivative, discarded unresolved energy, a stale sea loan, and drawing before the horizon program arrives. Source bytes are restored after each. API documentation is regenerated.

Pool-only preparation includes no sea programs. A late sea asks for both programs through the shared optional queue, and draws neither half until the pair is ready; the current picture keeps running. Exact captures prepare immediately. Empty pool-only loans discard a preceding sea, and invalid descriptions are named. Baseline four-storage bindings pass in the simulator, with no vertex storage buffer. DXIL and SPIR-V were usable at this checkpoint. The generated WGSL bank instead held Slang E56005 refusals for explicit `precise` declarations in the wave kernel; the earlier wording that WGSL was generated overstated that result. The follow-up omits that unsupported qualifier only for WGSL and adds a test of every browser-reachable renderer and sea preparation program. Deliberately storing a refusal fails that test. Real browser execution remains for the browser stage.

That follow-up passes all 43 liquid and 12 WebGPU tests on Blood 0.0.30. Its actual native WebGPU offscreen test draws a different 160 x 90 picture when the sea is lent, through the generated WGSL, with no renderer diagnostics. This is native WebGPU execution, before the separate browser proof.

## Limits and next stage

The subsequent [optics and shore checkpoint](sea-optics.md) records the accepted coast, wet models, foam and its complete 0.0.30 timing set. The costs above remain the earlier surface-only measurements.

The next work is shared pool/sea optics, screen reflections, wet shoreline and foam, then sea buoyancy and the browser proof. A slow camera turn, night/noon shore pictures and the unchanged plate-only Last light comparison remain to be completed. This stage has no breaking waves, underwater view, wakes or rivers.

Gravity-wave superposition is based on Finch, GPU Gems chapter 1 (2004). Gradient-noise interpolation follows Perlin, "Improving Noise" (2002). Directions, coefficients, envelopes, phase bends, filtering and implementation are ours. No third-party engine source was used.
