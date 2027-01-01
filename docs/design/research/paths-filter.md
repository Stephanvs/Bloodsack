# Reconstructing moving paths

Status: experimental, off by default. The ceiling grid and cool street ball are improved, and mean light is within one
percent of the frozen truth in the tested rooms and three percent in the street. Moving-light clouds remain visible after
the last adaptive sampling attempt. Keep the experiment joined and available for research, without recommending it as a
settled game-quality mode. Sharp mirrors stay grainy, glass is limited, and changing light can leave a short ghost tail.

Final private textures use 68.43 MB at 1280 by 720, versus 195.61 MB before compression. Under shared load, three runs of
24 moving frames give roughly 4.56 ms for Cornell and 14.88 ms for the 1000-light street. These GPU timestamp measurements
are not accepted quiet performance results; a general 16 ms guarantee is unproven.

| Final compact sequence, twelve4096-spp moments | Mean light over truth | Relative RGB L1 |
|---|---:|---:|
| Camera | 0.99749 | 0.07055 |
| Moving light | 1.00562 | 0.11497 |
| Moving object | 0.99487 | 0.05833 |
| Textured camera path | 0.99150 | 0.03389 |
| Street | 0.99062 | 0.14979 |

Earlier versions and their measurements remain below. The final compact-storage manifest records source and picture hashes,
precision controls, stage means and repeated rough timings.

```blood
paths.Tracer.set_player(paths.Player { tracing: .Always, filter: true })
```

No new layer is needed. `.Still` ignores `filter`. Its seven existing native shader payloads, including its hardware-ray
variant, remain byte-identical. With `least: 0`, the default, its stopping rule is the old rule. Reference captures set
`least: 4096, most: 4096` so adaptive convergence cannot finish early. A game without `paths.Traced` runs none of this code.

## Method and sources

This is original code based on published ideas, with no vendor implementation copied:

- Schied et al., *Spatiotemporal Variance-Guided Filtering: Real-Time Reconstruction for Path-Traced Global Illumination*,
  High Performance Graphics 2017. [Primary description](https://research.nvidia.com/publication/2017-07_spatiotemporal-variance-guided-filtering-real-time-reconstruction-path-traced).
- Schied, Peters and Dachsbacher, *Gradient Estimation for Real-time Adaptive Temporal Filtering*, 2018.
  [DOI 10.1145/3233301](https://doi.org/10.1145/3233301). Sparse same-random transport probes are inspired by this work;
  this implementation does not implement its full path replay or reconnection method.

The moving estimator traces one independently seeded path per pixel and frame, adding a second where previous validated
history is short or transport probes react. It uses the existing transport function.
Primary emission is removed, and reflected radiance is divided by the material's response under unit lighting, including
its dielectric coat. The filter works on that signal; current response and emission are reapplied afterward. This leaves
the surface's colour texture outside the blur. Unlike the accumulating Still estimator, this estimator does not redistribute
rare bright samples through an 8 by 8 block. The nonlinear reconstruction is biased; the measured energy loss matters.

One rotating location in each 8 by 8 stratum traces the previous frame's random sequence in the current scene. Its difference
from the previous raw signal produces a local reactive weight. Camera movement can decorrelate these approximate probes,
so false rejection is possible. Ordinary lamp or object movement does not reset the whole picture. Scene identity layout,
view, size, cut, missing ray scene and device changes invalidate history.

Temporal reprojection uses motion plus previous jitter minus current jitter. Four taps are independently checked for
primary ray identity, normal, expected previous linear depth and roughness. History is capped at 24 diffuse frames,
8 moderately rough frames, and 3 glossy frames. Below roughness 0.15 no history or spatial reuse is attempted: reflected
objects have virtual motion that the surface's motion does not describe. Glass remains an existing tracer limitation;
it is drawn afterward, and light does not refract through it.

Local luminance moments bootstrap variance. Neighbourhood clipping and sparse transport changes shorten history, including
when light comes out of black. Six conservative a-trous levels use strides 1, 2, 4, 8, 1 and 1. The first is 9 by 9 around short histories
and otherwise 5 by 5; later levels are 5 by 5. Normal, identity, roughness and distance
from the local surface plane stop edges. Comparing raw neighbouring depths was wrong on oblique walls and produced streaks;
the native oblique-plane check now exercises that case. Variance on both sides supports sparse bright samples. Only the
first spatial level feeds the next frame, to avoid accumulating the widest blur.

## Lifetime and loading

The six reconstruction programs join `render.Preparation` as Later only when filtered Always is selected; otherwise they
are Last. The optional stage meter joins Later only for explicit inspection. The strict deferred-pipeline test prepares the
inventory first, then creates no additional pipeline while moving or changing a lamp.

Normal filtered drawing allocates nine full-size RGBA16F textures, one full-size R16F degree texture, and an RGBA32F probe
texture at one eighth of each dimension. This is about 74.25 private bytes per pixel, or 68.43 MB at 720p. The previous
full-float version including degrees used 212.25 bytes per pixel, or 195.61 MB. Previous raw storage is reused as spatial
scratch after probe replay. The unused preceding base difference texture holds primary emission; it is borrowed, not owned
or released by the filter. Current material response is recomputed from existing renderer maps.

The old photo-path resources still exist separately: about 40 bytes per pixel plus coarse buffers, or roughly 37 MB at 720p.
Thus total private path resources are roughly 105 MB, before shared ray geometry and the renderer's own maps. Explicit
`inspect_stages(true)` adds a full-size RGBA32F response copy and a nine-stage reduction buffer; those are not normal drawing
or timing costs. No filter allocation happens in Still. Switching it off releases the filter textures. A partial allocation
failure releases what succeeded, reports once, and uses the original unfiltered paths. Switching the option off and on
retries after memory is made available.

## Reproduction

Build the offscreen fixture and independent reference from the workspace:

```sh
blood build paths_check.main -o .scratch/paths-filter/motion.exe
blood build reference.cli.main -o .scratch/paths-filter/reference.exe
```

For `camera`, `light`, `object`, `texture` and `street`, run:

```sh
python examples/paths_check/motion.py capture camera --binary .scratch/paths-filter/motion.exe --part moving --out .scratch/paths-filter/quality
python examples/paths_check/motion.py capture camera --binary .scratch/paths-filter/motion.exe --part truth --count 12 --out .scratch/paths-filter/quality
python examples/paths_check/motion.py analyse camera --out .scratch/paths-filter/quality --exposure 0.004 --reference .scratch/paths-filter/reference.exe
```

The first three paths use Cornell. The textured camera path uses `mover`, exposure 0.0035; street uses 1000 lamps and exposure
0.045. Each path is 72 deterministic frames, sampled at moments 5, 11, ..., 71. Each frozen truth traces all 4096 samples
with the unchanged Still estimator. Each strip has raw, filtered and truth from left to right. Data stays in `.scratch`;
the evidence manifest retains source, seeds and SHA-256 hashes. The truth shares the transport integrator with the candidate,
so a bias in both is invisible.

HDR-FLIP uses the existing reference implementation. The temporal measure is RMS change of luminance error at each screen
pixel between the twelve moments, six frames apart. Subtracting truth removes intended lighting changes, but this measure
includes edge motion; it is not motion-compensated or a claim about consecutive-frame flicker. Visual inspection is required
beside it. Relative light and RGB L1 are weighted by total reference energy, so entirely dark moments do not become 0/0
ratios or hide a nonzero candidate.

The independent check uses Cornell at 320 by 180, 1024 CPU samples, seeds 1 and 2, four threads, and a 4096-sample Still
capture with a static camera. `cpu-score` applies exactly the existing visible-lamp exclusion from `Truth.without_lamps`:
296 of 57600 pixels, including its one-pixel rim. The CPU seeds differ by HDR-FLIP 0.01919. Still against their mean has
HDR-FLIP 0.02200 and light ratio 1.005263, within the old table's Cornell result of 0.026 and 1.005. Without this existing
exclusion, a visible CPU lamp absent from the raster geometry dominates the error.

```sh
.scratch/paths-filter/reference.exe render cornell --width 320 --height 180 --samples 1024 --seed 1 --threads 4 --out .scratch/paths-filter/cpu/a
.scratch/paths-filter/reference.exe render cornell --width 320 --height 180 --samples 1024 --seed 2 --threads 4 --out .scratch/paths-filter/cpu/b
.scratch/paths-filter/motion.exe motion static cornell truth .scratch/paths-filter/cpu/still 320 180 4096 0
python examples/paths_check/motion.py cpu-score --out .scratch/paths-filter/cpu --reference .scratch/paths-filter/reference.exe
```

The native sanity command exercises the actual compiled shaders with controlled textures. Its accepted-history control is
essential: a shader that rejects everything must fail too. Cases cover identity, depth, normals, sharp reflection,
motion, each jitter offset, lamp-off, an oblique plane and spatial edges. `motion_faults.py` deliberately breaks inventory,
lifetime, fixed sample limits, topology, temporal rejection, motion, jitter and lamp-off clipping, and restores every edited
source and generated byte afterward. Compiler refusals do not count as a caught behavioural fault.

For the GPU timing, arrange a quiet interval and run three numbered rounds through the shared card-turn runner, each under
two minutes. `motion_time.py` takes a five-second CPU sample first and refuses more than 20 percent. It alternates raw and
filtered order for six existing scenes. Every model must be ready for hardware rays, followed by 16 warmup frames and 24
measured moving frames. GPU timestamps separately name path sampling, sparse probes, reconstruction, total paths and the
whole frame. Captures, readbacks, shader preparation and CPU reference work are excluded. Performance remains pending until
these rounds have been accepted.

## Frozen geometry and shutter check

The first exploratory street sequence did not explicitly wait for all ray models. Its early moments are not accepted as a
quality baseline. The capture fixture now warms with unfiltered paths until the complete hardware ray scene is ready,
then restarts the chosen estimator and cuts history before its first moving frame.

At street moment 59, a no-jitter moving frame and its 4096-sample frozen Still truth have byte-identical depth (230400 bytes),
surface normals/roughness (460800 bytes), albedo (230400 bytes), and camera/instance proof (14677 bytes). Both have zero ray
models behind. Hashes are in [paths-filter-geometry.json](paths-filter-geometry.json). `platform.Plain` includes no lens film,
so neither picture has motion blur. Ordinary captures integrate subpixel jitter for antialiasing only; the existing Still
bright-sample redistribution may spread rare light over its 8 by 8 block, independently of geometry.

Reproduce the geometry check with `motion camera street raw FOLDER 320 180 72 59 proof` and
`motion camera street truth FOLDER 320 180 4096 59 proof`. Compare their `59-depth.bin`, `59-surface.bin`,
`59-albedo.bin` and `59-geometry.json`. The `proof` argument disables jitter in both.

## Moving-only lamp proposal

The original moving estimator resampled 16 uniform candidates by their expected contribution. It was unbiased, but often
saw no useful candidate among 1000 street lamps. A balanced spatial tree now proposes a lamp at every bounce. Interior
weights use distance to bounds, source extent, strength, surface response and angle; leaf weights use the existing `worth`
function. Range rejection is conservative. A positive floor keeps heuristic interior weights from losing support. Each
actual branch probability is multiplied into the leaf probability, and the sampled contribution is divided by that exact
probability. Thus the expectation is the sum of all lamp contributions; heuristic bounds change variance, not that sum.
Still has no tree hook and keeps all seven native shader payloads unchanged.

At street moment 59, with complete geometry, no jitter, and one independently traced path using sample index zero, old raw
proposal versus new raw proposal has relative RGB L1 1.20584 versus 0.69499 and RMSE 5.40720 versus 1.81300. Relative mean
light is 1.01660 versus 0.99423. These are unfiltered samples. Depth, surface, albedo and camera/instance proof remain
byte-identical. [Evidence and hashes](paths-filter-lamps.json). The strip stays under `.scratch/paths-filter/lamp-choice/`.

The native probability control uses 1024 colocated point lamps of unequal strengths, compared with one lamp of their combined
strength, at one bounce. A complete balanced tree makes this a zero-variance control: sibling geometry factors cancel and
leaf probability is proportional to strength. Relative RGB L1 is 0.00000016454. Removing the probability division fails with
relative RGB L1 0.998731. A deliberately duplicated leaf also fails the coverage test. Run `lamp-tree-check` and
`motion_faults.py --lamp-only --out FILE`. The tree has one leaf per lamp, deterministic median splits, and logarithmic depth.
Its buffer is rebuilt only when the light words change and is released with the moving resources.

A rough run under shared load, through the card-turn runner, used 24 moving frames after 16 ready warmups at 1280 by 720.
Median GPU times were sample 1.6384 ms, sparse probes 0.3261 ms, reconstruction 1.1566 ms, all path passes 3.1677 ms and the
whole frame 8.4799 ms. This was not a quiet accepted measurement and establishes only that quality work has room below 16 ms.
Exact timing is deferred until the picture is settled.

## Energy through reconstruction

Optional `Tracer.inspect_stages(true)` adds GPU group sums for raw radiance, temporal output before current clipping,
clipped output, and each spatial level. It is off by default and adds neither a buffer nor a dispatch then. The fixture's
`stages` mode verifies the raw sum against direct texture readback and checks that every stage counted all pixels. The
strict deferred-inventory and buffer-release check covers this diagnostic mode too.

The spatial operator now computes a symmetric pair weight and each pixel's total degree, then exchanges
`w(p,q)/max(degree(p),degree(q)) * (colour(q)-colour(p))`. Every exchange has an equal opposite, including at image and
surface boundaries. This preserves the demodulated RGB sum without a global brightness correction. Normal and plane terms
are symmetric too. Clipping is allowed only where a local transport probe detected change; a quiet dark sample must not erase
an earlier rare bright path. The before-current-clipping value already includes prior-frame filtering losses through history.

Across twelve moments, mean light over frozen truth changed as follows. Full stage values and hashes are in
[paths-filter-energy.json](paths-filter-energy.json).

| Path | Raw | Temporal before current clipping | Clipped | Final spatial |
|---|---:|---:|---:|---:|
| Camera, before | 1.00069 | 0.98611 | 0.98392 | 0.98069 |
| Camera, corrected | 1.00069 | 0.99835 | 0.99761 | 0.99760 |
| Street, before | 0.99778 | 0.96675 | 0.95263 | 0.93479 |
| Street, corrected | 0.99778 | 0.99042 | 0.98467 | 0.98471 |
| Moving light, corrected | 0.99438 | 1.00047 | 0.99927 | 0.99923 |

A native asymmetric-impulse check preserves its RGB sum; replacing the symmetric denominator by the current pixel's degree
fails it. Removing probe gating fails a separate quiet-dark-sample control. Identity, depth, normals, jitter, lamp-off,
oblique planes and surface/depth edges still have accepted controls and deliberate failing variants. These results establish
mean behavior, not an artifact-free picture: the ceiling still has fine grid residue, and the street ball is too cool.
The next visual check uses six consecutive frames, rather than hiding that residue in a still.


## Ceiling grid and curved replay

Two fine stride-1 exchanges now follow strides 1, 2, 4 and 8. The first level alone still feeds history. In the ceiling crop
(top-left 104,8; 80 by 20 pixels), the mean four-neighbour high-frequency residual across frames 54 to 59 falls from 1.129
nits to 0.189 nits. The two-pixel parity residual falls from 0.247 to 0.026 nits. These screen-space measures identify the
fine grid, not a motion-compensated flicker score. Six consecutive nearest-neighbour enlargements show that the visible grid
is much reduced, rather than choosing a favourable still. The exchanges remain conservative.

The street ball has roughness 0.9 and a 24-frame diffuse cap. Its actual history was only 1.23 samples at the median:
nearest-pixel replay on a curve interpreted differences of a few percent as changed lighting. A frozen no-jitter control
keeps 25 samples and is warm, as is the mean of 120 independent frozen raw samples. The moving estimator was not imposing
grey. The probe now allows up to ten percent for angular displacement between replayed normals. Flat surfaces retain their
sensitive change test. The ball's median history rises to 3.74 and B/G falls from 0.659 to 0.621, toward the truth's 0.571.
A globally wider change band was rejected because it delayed moving lights. More restrictive normal mixing did not help.

| Twelve-moment sequence | Mean light over truth | Relative RGB L1 before | Relative RGB L1 after |
|---|---:|---:|---:|
| Camera | 0.99745 | 0.07523 | 0.07475 |
| Street | 0.98462 | 0.16027 | 0.15829 |
| Moving light | 0.99909 | 0.13532 | 0.13082 |

The lamp-off tail is unchanged within 0.00006 nits at the checked moments. Moving-light pictures use moments 17, 35 and 53;
moment 59 is black because the lamp has left the sealed room. The moving back wall still had soft clouds; that prompted the last adaptive attempt recorded below. Sharp reflections and glass remain limitations, and the filter stays opt-in.

[paths-filter-detail.json](paths-filter-detail.json) records the measurements and deliberate failing variants. Reproduce
controls with `python examples/paths_check/motion_detail.py --binary BINARY --kind ceiling|ball --out FOLDER`.
`motion_faults.py --detail-only` removes the fine finishing levels and the curved replay allowance in turn, and catches both
through actual rendered pictures. `motion ... 120 59 proof hold` freezes the moving estimator at moment 59 without changing
its independent random sequence. Diagnostic `stages` captures include actual history lengths and sparse transport probes.


## Final moving-wall attempt

A frame still traces at least one path everywhere. It now traces a second independent path where previous validated history
has fewer than four frames, or where a nearby prior probe detected changed light. Admission uses only previous evidence, so
the energy of the current random path cannot choose whether it is averaged. Probe replay repeats the same one- or two-path
estimator. Its first spatial level has a wider symmetric kernel where either end has short history, then narrows as history
grows. The remaining levels and fine finishing passes keep the previous edge rules.

| Sequence | Mean light over truth | RGB L1 before | RGB L1 after |
|---|---:|---:|---:|
| Camera | 0.99755 | 0.07475 | 0.07049 |
| Street | 0.99054 | 0.15829 | 0.14975 |
| Moving light | 1.00566 | 0.13082 | 0.11497 |

At moving-light moments 17, 35 and 53, mean paths per pixel are 1.372, 1.456 and 1.477. At moment 35, 26,285 of 57,600 pixels
receive a second path. The whole 720p Cornell frame costs roughly 4.682 ms versus 3.128 ms before this attempt. Sampling is
1.372 ms, probes 0.319 ms, and reconstruction 2.866 ms. These are medians of three run medians, 24 moving frames per run,
ABBAAB order through the card-turn runner, under shared load. They are not accepted quiet performance measurements.

The moving back wall is improved, but soft clouds are still clearly visible in the six consecutive enlarged frames 30 to 35.
This was the last quality attempt. The filter remains off by default and explicitly experimental; it is not offered as a
settled game-quality choice in the guide. Sharp mirrors stay grainy, glass is still an integrator limitation, and changing
light can produce clouds and a short ghost tail. Memory work follows without another quality redesign.

[paths-filter-adaptive.json](paths-filter-adaptive.json) records the numbers. Actual native controls verify that the wider
kernel reaches a fourth neighbour on a young history, narrows on an old one, and conserves the sum. A frozen adaptive scene
keeps all 82 central ball pixels at 25 samples. Deliberately disabling the wide kernel or replaying only the first of a saved
two-path sample fails those controls (`motion_faults.py --adaptive-only`).


## Compact storage and final handover

The filter's private allocation is now 74.25 bytes per pixel, about 35 percent of the preceding full-float version. An actual
allocation counter checks all eleven textures by their private resource label, separately from temporary renderer uploads.
At 160 by 90 it counts 1,069,440 bytes including padded probes; the exact 720p allocation is 68,428,800 bytes.

RGB radiance, variance and luminance moments are stored as `log2(1 + value)` in half textures, then decoded before all
filter arithmetic. Depth history uses the same logarithmic range; the spatial plane test retains the original full-precision
depth map. Normals and roughness retain their renderer precision. History counts through 25 are representable exactly.
Surface identities and the one/two-path flag use exact finite normal-half bit patterns, including the maximum 8192 ray
instances. They are never rounded as numerical half integers. The check also guards the ray-instance limit against growth.

Native half storage rounded downward, and the nominal half-pack instruction did too. A deliberately tested float-bit
nearest-even conversion now precedes storage. The actual half-target round trips give relative RGB errors of 0.000166 at
0.0001, zero at 1, and 0.001873 at 100,000,000. Variance 10^16 returns with relative error 0.003750. The controls allow 0.6
percent for RGB and 1.2 percent for large variance. Storing linear HDR, rounding identities numerically, skipping explicit
rounding, and restoring full-float allocations must each fail their corresponding control.

Against the same full-float adaptive frames, relative RGB L1 differences are 0.000488 for camera, 0.000420 for moving light,
and 0.001368 for street. All twelve-moment energy targets still hold; the main table above uses these compact pictures.
The spatial operator is conservative before storage quantization. Its native sum control now allows the measured half
precision bound; no gain correction is applied.

The 720p rough medians of three run medians are:

| Scene | Sampling | Probes | Reconstruction | All paths | Whole frame |
|---|---:|---:|---:|---:|---:|
| Cornell | 1.311 ms | 0.315 ms | 2.797 ms | 4.450 ms | 4.556 ms |
| 1000-light street | 3.866 ms | 0.532 ms | 4.733 ms | 9.252 ms | 14.879 ms |

Each run contains 24 moving frames after complete hardware-ray readiness and 16 warmup frames. Cornell/street order was
ABBAAB, under shared load, through the card-turn runner. Inspection and readback are disabled. The street's run medians range
from 14.863 to 15.217 ms. Quiet accepted timing and a general 16 ms claim remain unproven.

The final lamp-off sequence reaches an error below five percent of lit-room energy two frames after the event. In the
six-frame dim halves of the flicker test, error does not settle within five percent of the dim target. Bright halves return
within five percent after one frame. These are aggregate energy bounds, not a per-pixel ghost-free claim. The six consecutive
moving-wall frames still show clouds, so the final recommendation is to retain this as an opt-in experiment, off by default.
No further quality attempt is planned for this piece.

[paths-filter-compact.json](paths-filter-compact.json) contains final stage sums, hashes, byte accounting, precision checks,
intentional failures and rough timing data. Reproduce storage faults with `motion_faults.py --compact-only`.


Final targeted validation passed 65 paths/fixture tests (56 executed, nine cached), ten generated WebGPU package tests,
18 native shader controls and all four compact-storage failing variants. Seven Still native shader payloads are unchanged.
The quality captures and native controls use Vulkan hardware rays; WebGPU catalog tests do not establish browser moving-path
rendering. Full CI verification and accepted quiet performance remain pending.
