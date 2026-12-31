# The second shadow scene stops at its speed gate

**Do not enable or land the separate shadow adapter.** The experiment at `ad1b36b0a7c0f15e9789a16b9fd95ef525e68a6c0c9befb758ebc8f3b2ffa1f1`, based on `ba7901a919b256ef46056aff9f3cd97b9f76c58198bbd48d75d29f152ae97b8a`, preserves the tested picture but misses both required gains. The [path tracer's hardware scene](hardware-rays-results.md) remains the useful, separate change.

| Median GPU milliseconds, 1920 by 1080 | Software shadows | Second hardware scene |
|---|---:|---:|
| Shadow pass | 0.322560 | 0.290816 |
| Required steady scene update | 0.000064 | 0.000080 |
| Shadow work, measured together | 0.322640 | 0.290896 |
| Whole frame | 5.357728 | 5.319232 |

Shadow work gains **1.11x**, below **2x**. Whole-frame time falls by **0.72%**, below **10%**. The shadow pass is only about 6% of this measured frame, so removing its cost entirely would still fall short of the whole-frame target if the other work stayed the same. The experiment does not establish that the extra acceleration structure alone caused the poor gain.

## Method and correctness

The RTX 3090 drew the static `street` scene through native Vulkan. Both modes retained the shared hardware ray scene, as a game with the path tracer would, while the hardware shadow mode added its own scene. Each process warmed 32 full frames, then measured one frame with `rests: false`, no camera jitter, and the same scene and seeds. Six pairs alternated software/hardware and hardware/software order under the shared GPU lock. [Raw samples](hardware-shadows-street.json) retain the revision, order and actual hardware-binding counts.

The twelve full-frame samples span 5.298 to 5.385 ms in software and 5.206 to 5.362 ms with hardware shadows. Shadow-pass samples span 0.315 to 0.328 and 0.282 to 0.296 ms. Those small spreads do not put either gate in doubt, so no pair was discarded or repeated.

The paired 320 by 180 HDR pictures use 64 measured frames after warmup. Relative RGB L1 differs by 0.00007097 and mean light by 0.00003208, within the unchanged 0.005 and 0.004 comparison bounds. The shadow pass bound an acceleration structure only in hardware mode. Body builds rose from 113 to 226: the second scene duplicated those of the shared one. Its extra memory bytes were not measured after the stop.

All 65 light-package tests passed. Four focused checked-simulator cases cover source ranges, allocation reuse, body sharing, removal and growing corner buffers. A native probe checks solid blockers, rough cut-outs and quantized glass tint in both modes while an instance moves and is removed. Four adapter mutations and a shader mutation that makes rough boards cast shadows all fail their regressions. The Vulkan validation layer was not used. Initial builds and moving-scene update cost are outside these steady-frame measurements.

To reproduce, check out the experimental revision above. The prototype alone supplies these commands:

```sh
python engine/vulkan/hardware_shadows.py prepare .scratch/native-shadows
python engine/vulkan/hardware_shadows.py compare .scratch/native-shadows --out .scratch/shadow-results
```

Hold the machine's exclusive GPU timing lock around `compare`. Exit 3 means at least one speed gate failed. The experimental `light.Options.shadow_by` requires explicit `.Card`; `.Best` stays on software. The prototype is retained for inspection, not recommended for games.

## The next useful seam is the shared room

Move `light.Dynamic` onto `rays.Room` before adding more private scenes. Its current field, bounce and openness queries still need the old `Things`, `Tri`, `Thing` and surface tables. Replacing shadows alone leaves that old scene as well as the shared one. Adapting the other light consumers is necessary to remove the duplicate geometry and CPU tree work, and may expose more substantial ray work to hardware.

That migration needs explicit decisions about the picture:

- Legacy lamp shadows skip cut-outs and bent solids. Shared rays can see their holes and posed geometry. Preserve a shadow-policy filter for a like-for-like comparison, or deliberately accept and document their new shadows.
- Legacy glass uses a quantized mean colour, `clear * 0.96`, the instance tint and alpha, and front-face or two-sided rules. A plain `trace_any` loses this coloured transmission. The shared query must carry the policy and material data needed for it.
- Legacy ray geometry appears at about 1,024 triangles per frame and selects at most 4,096 instances. Shared rays have different build budgets, a limit of 8,192 instances and shapes supplied outside the renderer. Moving light onto that scene changes when models begin to shade and which things can take part.
- The old software walk can tint twice exactly on the diagonal shared by two coplanar glass triangles. Hardware edge ownership need not report the same candidates. Keep image tolerances and explicit edge cases; do not assume exact per-triangle equality there.
- Field and bounce consumers use their own mean coat and glow data, nearest-hit normals and tint-before-hit operations. Their conversion to shared facts needs reference-picture checks as well as traversal tests.

Only then repeat the same shadow and whole-frame gates, including the cost of changed or bent geometry. This experiment stops here; it does not change automatic shadow selection.
