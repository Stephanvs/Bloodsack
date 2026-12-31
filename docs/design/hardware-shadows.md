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

Consider moving `light.Dynamic` onto `rays.Room` before adding more private scenes. Its current field and bounce queries still need the old `Things`, `Tri`, `Thing` and surface tables. Openness reads screen depth and needs none of those tables. Replacing shadows alone leaves that old scene as well as the shared one. Adapting the other light consumers is necessary to remove the duplicate geometry and CPU tree work, and may expose more substantial ray work to hardware.

That migration needs explicit decisions about the picture:

- Legacy lamp shadows skip cut-outs and bent solids. Shared rays can see their holes and posed geometry. Preserve a shadow-policy filter for a like-for-like comparison, or deliberately accept and document their new shadows.
- Legacy glass uses a quantized mean colour, `clear * 0.96`, the instance tint and alpha, and front-face or two-sided rules. A plain `trace_any` loses this coloured transmission. The shared query must carry the policy and material data needed for it.
- Legacy ray geometry appears at about 1,024 triangles per frame and selects at most 4,096 instances. Shared rays have different build budgets, a limit of 8,192 instances and shapes supplied outside the renderer. Moving light onto that scene changes when models begin to shade and which things can take part.
- The old software walk can tint twice exactly on the diagonal shared by two coplanar glass triangles. Hardware edge ownership need not report the same candidates. Keep image tolerances and explicit edge cases; do not assume exact per-triangle equality there.
- Field and bounce consumers use their own mean coat and glow data, nearest-hit normals and tint-before-hit operations. Their conversion to shared facts needs reference-picture checks as well as traversal tests.

Only then repeat the same shadow and whole-frame gates, including the cost of changed or bent geometry. This experiment stops here; it does not change automatic shadow selection.

## The shared-room measurement

**The profile clears the planning threshold; implementation waits for coordination with the light-state work.** The [one-page migration plan](shared-light-room-plan.md) records the picture policy and the deletion steps. This measurement uses joined `b6d10bd55f9aadc455ef5c31c08c1ebd22a474fa860decd104869e17b2a55203`, without the rejected shadow prototype. All 1,503 tracked engine files in the measured copy are byte-identical to that revision.

| Median milliseconds, 1920 by 1080 | Street, still | Hall + glass, still | Street, moving | Hall + glass, moving |
|---|---:|---:|---:|---:|
| Ray-bearing GPU kernels, counted together | 1.795072 | 2.769920 | 1.828352 | 2.988032 |
| GPU saving estimate, ray time x (1 - 1/2.42) | **1.053307** | **1.625325** | **1.072835** | **1.753308** |
| Private-scene CPU work | 0.003350 | 0.002550 | 0.180100 | 0.184000 |
| Whole-frame GPU time, for context | 5.391728 | 19.035344 | 5.424496 | 19.268496 |

Either scene exceeds the 0.8 ms GPU planning threshold. Neither reaches 0.5 ms CPU. CPU and GPU savings are separate resources, so they are not added into a claimed frame-time reduction. The path tracer's 2.42x is an assumption transferred to different shaders. The ray-bearing kernels also evaluate light and samples: charging their whole time to walking deliberately overestimates the eligible work. Actual migration gain must include shared construction, pose updates, compatibility filtering, textures and bindings. No new shared scene or hardware query runs in this profile.

Every dynamic-light pass is below; GPU times are medians, in milliseconds. **R** marks private-scene ray walking. The field kernel is nested inside `light field` and must not be added to that row when summing total light cost. Its picks, reach and learning work is excluded from the saving estimate. Both bounce draw and bounce share trace the private tree. **D** marks screen-depth sampling, which sharing a room cannot accelerate. Other rows contain no private-scene ray walk.

| GPU pass | Walk | Street still | Hall still | Street moving | Hall moving |
|---|:---:|---:|---:|---:|---:|
| light lamps | | 0.001280 | 0.001344 | 0.007520 | 0.004720 |
| light things | | 0.000096 | 0.000096 | 0.002896 | 0.002896 |
| light lists | | 0.028848 | 0.020016 | 0.026544 | 0.018464 |
| light field, whole group | part | 0.921600 | 0.885760 | 0.928768 | 0.928256 |
| field ray kernel, inside that group | R | 0.385536 | 0.330752 | 0.400896 | 0.386048 |
| light shadows, atlas rasterization | | 0.000000 | 0.000000 | 0.035840 | 0.078848 |
| light glass, atlas rasterization | | 0.000000 | 0.000000 | 0.000000 | 0.014336 |
| light depth | | 0.057344 | 0.094208 | 0.057344 | 0.094208 |
| light shade rays | R | 0.318464 | 0.668672 | 0.315392 | 0.694272 |
| light shade steady | | 0.106496 | 0.185344 | 0.104448 | 0.182784 |
| light shade smooth | | 0.388096 | 0.431616 | 0.382976 | 0.427008 |
| light direct | | 0.869376 | 6.928896 | 0.862208 | 6.876672 |
| light open | D | 0.191488 | 0.225280 | 0.188416 | 0.222720 |
| light open steady | | 0.099328 | 0.113664 | 0.098304 | 0.112640 |
| light bounce draw | R | 0.795648 | 1.435136 | 0.818176 | 1.537024 |
| light bounce share | R | 0.270848 | 0.329728 | 0.278528 | 0.361472 |
| light bounce steady | | 0.177152 | 0.206848 | 0.175104 | 0.204800 |
| light bounce smooth | | 0.312320 | 0.360448 | 0.308224 | 0.358400 |
| light gloss smooth | | 0.232448 | 0.265728 | 0.228352 | 0.262144 |
| light around | | 0.321536 | 0.380928 | 0.317440 | 0.371712 |
| light air | | 0.000000 | 0.000000 | 0.000000 | 0.000000 |

The CPU measurement wraps the actual `light things` pass once per fresh full frame, using `Gpu.now_ns`. It includes `Studies.go_on`, instance selection/tree/table construction, staging writes and recording uploads. No per-pass replay consumes the change before timing it. Still frames have no pending model arrival; startup tree building is outside this steady-frame profile. The moving variants move twelve ordinary objects by alternating +/-1 cm and change the pose of one arm with 1,600 bending triangles plus a 12-triangle base. The legacy scene represents bending in its rest pose and skips bent solids for visibility rays, so no CPU deformation-rebuild saving is claimed. Shared pose work can add cost. The CPU numbers are gross removable-pass bounds; eligibility and material policy may retain some work.

Street is the same `street(1000)` with 110 instances. The indoor scene is the closed `hall()` with 120 candle lamps and 114 instances, including three 4 by 2.4 metre glass panes 0.5, 0.6 and 0.7 metres ahead of the eye, clear 0.9 and RGB (0.8, 0.9, 1). The moving variants add the arm, so have 111 and 115 instances. Models, lights and eye stay otherwise unchanged. The large indoor direct-light and transparent rendering cost is included in whole-frame time, outside the ray estimate.

Five fresh processes per condition each warm 32 full frames and measure 12 more, giving 60 samples per condition. Forward condition order is street still, hall still, street moving, hall moving; odd repetitions reverse it. Native Vulkan timestamps measure the existing pass groups and one nested field kernel. A forwarding layer and CPU pass wrapper live only in the measurement example. `rests: false`, exact rendering, zero jitter, offscreen textures and dummy audio apply throughout. One exclusive card-lock turn covers the repeated run, with no samples discarded or repeated. Ray-time session medians span 1.752-1.862, 2.727-2.797, 1.808-1.852 and 2.930-3.290 ms respectively; even the lowest session estimate exceeds the GPU threshold. Moving CPU session medians span 0.169-0.199 and 0.172-0.201 ms. This is the one RTX 3090, with zero new graphics-driver events; Vulkan validation was not used. No new reference-picture or engine test run was needed for an unchanged engine. CI verification remains pending.

[Raw per-frame timings and medians](hardware-light-profile.json) retain the engine source hash and all repeated samples. The [measurement tool](light-profile.py) prepares a private copy and never edits the engine under test:

```sh
python docs/design/light-profile.py prepare .scratch/native-light-profile
# Hold the host's exclusive GPU timing lock around this command:
python docs/design/light-profile.py measure .scratch/native-light-profile --out .scratch/light-profile-results
python docs/design/light-profile.py summarize .scratch/native-light-profile .scratch/light-profile-results --out results.json
```

Use the pinned Blood toolchain and fetch the desktop native libraries first. Preparation refuses a dirty engine or fixture source and records a hash before and after the build. The emitted profiler source is kept in the tool; its only driver change adds timestamps around the existing field ray kernel. The tool reports `plan and wait` when either requested threshold is met. This report does not select a new light backend.
