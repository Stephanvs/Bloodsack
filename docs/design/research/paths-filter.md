# Reconstructing moving paths

Status: experimental, off by default. Do not enable this as the game's normal path-traced mode yet. It removes much of the
grain in diffuse rooms and keeps a checkered surface sharp, but dynamic light and many small lights still expose bias.
The timing and complete evidence table are recorded separately after the final measured build.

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

The moving estimator traces one independently seeded path per pixel and frame, using the existing transport function.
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
when light comes out of black. Four 5 by 5 a-trous levels use strides 1, 2, 4 and 8. Normal, identity, roughness and distance
from the local surface plane stop edges. Comparing raw neighbouring depths was wrong on oblique walls and produced streaks;
the native oblique-plane check now exercises that case. Variance on both sides supports sparse bright samples. Only the
first spatial level feeds the next frame, to avoid accumulating the widest blur.

## Lifetime and loading

The five programs are in `render.Preparation` as Later only when filtered Always is selected; otherwise they are Last.
The strict deferred-pipeline test prepares the inventory first, then creates no additional pipeline while moving or changing
a lamp. The option allocates 13 full-resolution RGBA32F textures and one RGBA32F texture at one eighth of each dimension:
about 208.25 extra bytes per pixel, or 191.9 MB at 1280 by 720, plus the old path resources. No allocation happens in Still.
Switching it off releases the filter textures. A partial allocation failure releases what succeeded, reports once, and
uses the original unfiltered paths. Switching the option off and on retries after memory is made available.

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
