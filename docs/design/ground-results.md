# Terrain uploads

`ground.show` keeps a terrain copy and a compact height and hole buffer. A small edit copies only
the changed 32-cell tiles into that copy, uploads their rows, and updates the hole-count parents.
Each parent above a tile is just one cell. Border heights reach both neighbours. The buffer itself
stays in place. Unchanged terrain sends no data and makes no heap allocations after the previous
frame's changed flags have been cleared.

Only changed tiles reject temporal history. The fragment reads its own tile flag, including when
a distant detail patch spans several tiles. New terrain, resized terrain and a new device still
reject all previous pixels. The surface and both shadow pipeline specifications are separate
functions so a host can prepare them before drawing.

## One hole per frame

The offscreen `ground_check.uploads.main` program draws 1024 by 1024 cells at 1920 by 1080 with
native Vulkan. Each frame opens a new, deterministic single-cell hole. There is no sun, so this
isolates uploads and the ordinary terrain surface from asynchronous far-shadow rounds. CPU elapsed
includes the edit, lending, drawing and waiting for submission. GPU elapsed is the complete driver
group. Byte counts run separately through `gpu.Summed`; timed runs do no driver hashing.

The frozen before executable uses terrain commit
`55e43ddd7279c8f5350fd728f8f37a0813f10cedb5526be0b48fa1c5da27cc96`.
The after executable uses the row uploads and local history change. Both were built in release
mode with Blood 0.0.27. Four executions ran in order before, after, before, after within one
exclusive graphics-card turn. Each execution has five rounds; a round warms three frames then
takes the upper median of twelve edited frames. Values below are medians of those five rounds.

| Execution | CPU ms per frame | GPU ms per frame |
|---|---:|---:|
| Before 1 | 15.7917 | 0.789920 |
| After 1 | 1.0482 | 0.279040 |
| Before 2 | 16.2013 | 0.790976 |
| After 2 | 1.0220 | 0.278336 |

Total driver traffic per edited frame fell from 9,870,136 to 85,076 bytes, a 99.14% reduction.
The old compact terrain data alone was 9,794,904 bytes. Uniform traffic is included in both
driver totals. An edit beside a tile boundary can touch several tiles and therefore upload more.
These are complete frames for this small benchmark, not a promise for every game.

## Checks

The CPU checks compare every height, border and hole-count parent after several edits with a
fresh complete buffer, and read the simulated GPU buffer back to check row offsets. They cover
resizing, replacement, device changes, and unchanged frames with zero driver calls and heap
allocations. Native D3D12 and Vulkan checks read motion: an edited tile rejects its old pixels,
an unchanged tile keeps its history, and the edited tile accepts history again next frame.
Deliberate faults remove tile refresh, break an ancestor sum, shift upload offsets, omit the
edited history flag and cut history everywhere; the corresponding checks must fail.

## Four ground materials

`ground.Style.layers` supplies up to four colour, normal and optional height pictures, each with a
roughness and a size in world metres. Low, high and steep material placement needs no painting.
`Terrain.paint_weights` stores optional four-byte cell mixes; an all-zero cell keeps those automatic
rules. The shader interpolates cell weights and uses picture height, or colour brightness, to keep
detail along a material seam. Painting changes appearance stamps, with neighbouring cells included,
so geometry and physics stamps stay unchanged while affected pixels reject old history.

Two adjacent power-of-two sizes blend by the logarithm of the pixel footprint. Colour always
samples the picture. Normal slopes and height variation are divided by their physical scale.
Smoothly blended offsets and quarter turns break repeated landmarks; normal variations turn
in their tangent frame. Images keep mip chains and up to 16x anisotropy. Host-loaded normal and height pictures recover their numeric values before generating
those mips, so sRGB image loading cannot bend a flat normal. A pending image keeps the plain default
until real pixels arrive. Empty layers keep the plain fragment shader, bindings and terrain buffer;
they do not allocate material images or a painted-weight buffer.

`ground_check.materials.main pictures PREFIX` writes near and far comparisons in daylight and under
a warm point lamp, at 1920 by 1080. The terrain is a deterministic 256-cell hill with automatic high
and steep regions and a painted moss patch. The 512-square textures are procedural: angled grass blades, earth pebbles and cracks, layered
rock and moss cushions. They cover 2.3 to 2.8 metres and use no external art.
`ground_check.materials.main time` draws eighteen modes with native Vulkan: near, far and
1.7-metre eye cameras, each at noon, evening and under a lamp, plain and layered. In each mode,
five rounds warm three frames and take the upper median of twelve measured frames. The table gives
the median of those five round medians, during one exclusive graphics-card turn. Texture creation,
map conversion and mip generation are warmed before the measured frames.

The following table records the first material implementation, before the refinement below.

| View and light | Plain frame ms | Layered frame ms | Plain terrain ms | Layered terrain ms |
|---|---:|---:|---:|---:|
| Near, daylight | 0.354304 | 0.924320 | 0.086400 | 0.657024 |
| Near, lamp | 0.242432 | 0.762144 | 0.086208 | 0.614144 |
| Far, daylight | 0.340960 | 0.679648 | 0.089568 | 0.428704 |
| Far, lamp | 0.226336 | 0.570016 | 0.086176 | 0.427904 |

This adds about 0.57 ms near the hill and 0.34 ms far away in daylight. Materials and lighting can
change the cost. The sun's far-map rounds cause some variation in the complete daylight frame.
The per-pass numbers separate that work from the material surface. The optional GPU cell weights
cost four bytes per cell; the terrain keeps another four bytes per cell only after mixed painting.
Each distinct material map also keeps a mip chain. A new style or newly arrived map may need a
pipeline or image conversion before it reaches these steady timings.

Known-answer checks cover normalised paint, cell-centre interpolation, automatic low/high/steep
weights, equal-version component replacement, seam history and saved mixes. Native D3D12 and Vulkan
read back known albedo, normal and roughness values, including opposite height maps at the same
painted seam. A native Vulkan image check shifts the pattern by fifty metres (25 complete repeats
of its first scale) and rejects repeated pixels. Deliberate faults remove paint history, saved
mixes, steep rock, height blending, numeric-map conversion and non-repeating sampling.

## Soft paint and distant material detail

Paint has a radial `(1 - distance_squared / radius_squared)^2` rim and an optional final strength.
Each stroke blends old coverage towards its target; uncovered coverage keeps automatic placement,
and erasing restores it gradually. Stored coverage has eight-bit precision. Painting advances only
appearance history, not collision or geometric bounds. Slow variation softens height and slope
boundaries. Empty layers still use the existing plain path and allocate no material resources.

The final refinement replaces detail fading with adjacent-size growth. There is no colour fade or
distance cutoff. A shared endpoint at each power boundary keeps the transition continuous. The
normal and height maps use the same sizes as colour, with relief divided by size. This avoids
full-strength, repeating normal marks on a distant meadow without turning it into one flat colour.

The next comparison alternates the frozen first-material executable and the final one twice in
one exclusive graphics-card turn: before, after, before, after. Every mode has five rounds, each
with three warm frames and twelve measured frames; each cell below is the median of those five
upper round medians, in milliseconds, at 1920 by 1080 with native Vulkan. The before executable
was built from `5cc1f03e2d79c3d9e5e18af993814cbe2a1ebadf0991159a7652f231765ed7ac`.
The after executable includes this refinement. Image creation and pipeline preparation are warmed.

| View | Before terrain 1 | After terrain 1 | Before terrain 2 | After terrain 2 |
|---|---:|---:|---:|---:|
| Near noon | 0.654944 | 0.430656 | 0.586304 | 0.433920 |
| Far noon | 0.425504 | 0.302336 | 0.428384 | 0.291904 |
| Near lamp | 0.649504 | 0.432864 | 0.587936 | 0.434368 |
| Far lamp | 0.425216 | 0.287360 | 0.428576 | 0.301088 |

These are steady pass times for this scene, not a bound for every terrain. Complete frame timings
also include the sun's far-map rounds. An earlier unpaired run of the discarded fade prototype had
transient slow plain and layered passes; the alternating measurements above replace that run.
The accepted views are near noon, far noon, far evening, and the lighthouse shore with the same
camera as its original plain comparison. Distant marks remain visible without the previous fade edge.

Low-sun row checks use four real normal maps and a deliberately striped stress map. At true
camera distances of 20, 50 and 100 metres, they measure five adjacent rows at the base repeat and
both grown repeat lengths, including a two-pixel search on each side. High-pass differences remove
slow lighting changes. A resolved pattern must have absolute repeat correlation below 0.6;
high-pass RMS below 1.5 counts as unresolved. Distant relief also has an RMS ceiling of 6 at
50 metres and 3.5 at 100. All 45 profiles pass. For the real maps, correlation stays below 0.478;
100-metre RMS is at most 2.96. A separate albedo check rejects flattening colour to its mean.

Deliberate faults remove the soft rim, stroke accumulation, uncovered automatic placement, scale
growth, normal relief attenuation, and colour retention; each relevant regression fails. Final
worlds59, ground14 and native6 tests cover saved coverage, painting without geometry rebuilds,
numeric normal/height filtering, roughness, seam detail and per-tile history. Full repository
verification remains for CI. Browser material results follow below; no Linux graphics result is claimed here.

The straight shadow boundaries in the far-evening hill are also present with every engine file
restored to `d4e2167e109836858ca126990355b8160017ed2aff4aa6786a7b7d6bf568c1ed`, using the same
scene and camera. Exact terrain rays toward the sun reproduce the same contour, and an ordinary full-detail model
and near maps extended from 80 to 800 metres agree. Eight native edge scans stay within four pixels
of the ray mask sampled in eight-pixel blocks: this is the low-sun silhouette, not map clipping.

## Deterministic cell choices

The material refinement initially chose offsets, quarter turns and slow placement variation with
frac(sin(...)*43758.5453). Sine approximations differ between graphics devices; multiplying their
small errors changed the selected cells. The Windows software-card row run caught this: moss at
20 metres and scale 4 had correlation 0.6535, above the unchanged 0.6 guard.

The shader and CPU weight query now share two wrapping 32-bit integer rounds, with the same
constants, cross-component updates and XOR shifts. Only the high 24 bits become a float, exactly
representable before multiplication by a power-of-two reciprocal. Seven known pairs include
negative cells and both signed endpoints; float conversion has known bit patterns too. A native
readback compares automatic placement at four cells with the public CPU weight query, accounting
for the documented brightness seam. Deliberate hash-round and CPU-placement faults fail these
regressions. No offset-choice or correlation-limit change was needed.

The same 45 row profiles pass on NVIDIA GeForce RTX 3090/native Vulkan and private lavapipe,
identified as llvmpipe (LLVM 23.1.8, 256 bits)/native Vulkan. Moss at 20 metres and scale 4 has
correlation 0.416542 on RTX and 0.401924 on lavapipe; high-pass RMS is 2.05746 and 2.10387.
The largest resolved-profile correlations are 0.480975 and 0.417834. Filtering and quantisation
still differ a little; integer turns and offsets do not depend on transcendental approximations.
The CPU known values and CPU/drawn-weight comparisons pass with either device selected.

The software renderer comes from the checksum-pinned Mesa archive used by the runtime proof.
It is unpacked privately and selected only by VK_DRIVER_FILES, with SDL fallback disabled for
that explicit ICD. Its manifest uses an absolute library path because the installed loader
rejects Mesa's relative DLL path. Nothing is installed or registered. Local WARP selection is
not available through SDL, so the exact GitHub software-card result remains pending CI.

Near-noon and far-noon were visually inspected after the hash change. Material transitions and
the rock face remain readable in both views. The earlier GPU
timing table describes the preceding hash implementation; this repair adds no new timing claim.

## Browser terrain and device recovery

The generated browser entry now selects ground.Show from the same retained-layer table as Film
and menus. ground.keep_ground/drop_ground keep its CPU copy, uploads, material images and sampler
across frame exports. A stale or wrong-type handle is refused by name. Without ground.Show the
browser keeps no ground handle or package dependency. The entry carries the original
platform.play_with world callback to both normal frames and recovery redraws, so ground.show is
lent exactly as in the desktop main rather than being replaced by a menu-only callback.
Active ground also marks the first picture's supplied surfaces in the inventory. Their shared
`given` lighting pass joins First, so waiting finishes before a real picture can advance Film.

examples/web_ground_check is an ordinary game with four materials, twelve original 64-square
colour/normal/height maps, a single B dig and a single P paint stroke. Repeated presses leave
those edits alone. Its native reference draws every frame through Direct3D12, default Film and
the actual ground layer. tools/web/ground-prove.mjs drives the same inputs in a private muted,
headless Edge process and checks the complete native state at six frames.

All six 480-by-270 pictures are byte-identical: initial, retained, dig, retained dig, paint and
retained paint. There are 777,600 compared pixels, zero channels differ. The allowed tolerance
stays at most one pixel in a thousand over 6/255 in any channel. Digging and painting must each
change more than 100 pixels, and the proof checks the actual ground_layer_fs pipeline, so an
absent terrain or ignored edit cannot pass.
The recorded dig changes 1,358 pixels over 6/255, and the paint changes 1,372.

The proof then destroys the real Edge GPUDevice. The complete world and game clock stay the
same; a new device recreates the material pipeline and shows the edited terrain. The recovered
picture is byte-identical to a fresh native renderer of that exact unchanged scene, another
129,600 pixels. It intentionally compares equal renderer lifetimes: the old accumulated Film
history is discarded on device reset and differs from this fresh picture at 870 pixels over 6.
No extra game update, shader change, host patch, tolerance increase or rendering downgrade is
used for the recovery comparison.

The ordinary web delivery is 2.3 MB and has 60 reachable shader entries. This is a functional proof,
not a startup or GPU timing result. Windows/Edge is proven here; Linux browser materials and
full repository CI remain pending. The example README gives the three reproduction commands.

On the joined inventory-test base, ground passes 18 tests, render 150, the browser builder 128
with one Linux-only skip, and the game fixture one. The browser layer audit includes ground.Show.
The terrain inventory regression prepares only First, refuses on-demand pipelines and draws both
plain and layered terrain. Leaving shared surface lighting in Later fails both its terrain and
renderer regressions; removing ground's preparation declaration fails the layer audit.


## Instance submission and its busy-ring path

Terrain keeps four view selections and reuses each across its surface and four near maps.
Patches share an instance buffer by mesh size; distant raw-page casters use four shared caches.
A stable selection retains a conservative union of visible patches, so a small turn adds newly
visible patches without uploading everything already included. Rasterization clips this superset.
A changed selection or placement resets it. Once the root is uploaded, drawing asks for the
global mesh directly; it does not choose and discard a CPU supplier for every patch when the
shader will resolve the same page table.

Each cache owns three upload slots. A CPU submission receipt says when a list was actually
submitted, independently of its backend handle; only then may a completion marker release that
slot. One marker covers all submitted uploads across every view and map; a later unsent upload
never joins that marker. Unchanged selections do not poll or create completion markers. SDL reuses handles, so comparing command numbers cannot prove completion. When all slots
are busy, current CPU records still draw in uniform groups of 64 patches. The 3,408-byte block
fits native Vulkan's 4 KiB slot limit. There is no per-patch fallback loop, wait or extra staging
allocation. Both families share their vertex rules and belong to the loading inventory. Paged
admission includes three uniform lifetimes, rounded to one-MiB backend chunks, as well as storage,
staging and retained CPU data.

The silent offscreen material proof accepts `pictures PREFIX vulkan busy` or
`pictures PREFIX direct3d12 busy`. Both comparison runs change placement identically; the busy
layer withholds only instance-buffer completion answers. Eighteen normal and eighteen forced-busy
1920-by-1080 pictures compare byte for byte on each backend, with 620 uniform-group draws per busy
run. These cover near, far and eye-height views, three lighting conditions, and plain and layered
surfaces. A separate native regression compares complete decorated paged pictures with the same
forced fallback on both backends. Cross-backend equality is a separate check.

Distant maps combine adjacent tiles only when they use the same immutable raw page and each
outer edge has one neighbour stride. Mixed edges split again, preserving every old snapped
vertex. The owner tree is charged to the source limit. Error bounds use the nearest tile in
such a rectangle and are compared with the independent finest-tile oracle. A root-only world
therefore submits one 128-by-128 raw patch instead of walking every finest tile per cleared map.

The current host meter allows 400 settling pictures, warms 400 successfully completed
`lens_film` pictures, then samples 240. A synthetic W input begins the walk at the first sample;
recorded positions must cross the fine-page boundary.
Native replaces the standard `tone` pass, so a counter watching `tone` never sees completion.
Hidden real-time runs use ordinary loading and explicitly disable sound. Earlier unpaced runs
bypassed inventory preparation and are not accepted as final still or walking costs.

The final meter uses one continuous drawing-thread kernel-plus-user interval across all 240
samples, including host input and pacing. It never sums short processor-clock intervals for the
headline mean. Thread-cycle counts give individual peak estimates, calibrated against that same
continuous interval. The processor clock's coarse accounting remains a limit on the estimates.
Three balanced rounds ran still then walk, in empty/ordinary/paged, paged/ordinary/empty and
ordinary/empty/paged order. Each mode has 720 measured pictures. All walks run from 8,310 to
8,341.866 metres across the 8,320-metre fine-page boundary, with zero pipeline misses.

Measured source: `988884fdec5e6e42adf1cbb5d0a1016ddaffde4c94de27ff146f6558a15072c9`.
[Per-run results and method](ground-drawing-times.json) keep the absolute costs and the paired
increments. The ordinary terrain is 1,024 cells square; paged terrain covers 16.384 km.

| Terrain | Largest still mean increment, ms | Largest walking mean increment, ms | Largest walking picture estimate above its empty mean, ms |
|---|---:|---:|---:|
| Ordinary | 0.261 | 0.586 | 2.655 |
| Paged | 0.456 | 0.651 | 2.861 |

Every paired mean meets the requested one-ms still and 1.5-ms walking increments. Some still
pairs subtract to a small negative value as the empty host varies; this is measurement variation,
not evidence that terrain saves work. The strict two-ms extra crossing-picture wish is not met
by the conservative peak estimate. The slowest paged host picture is 3.707 ms total. Empty hosts
also peak: up to 3.467 ms still and 2.689 ms walking. Those empty maxima are reported separately,
not subtracted to manufacture a peak pass. No further peak tuning is claimed by this piece.

The native suite passes 16 tests. Both backends match the 516,533-texel far-depth oracle exactly;
the 188,802-texel whole-terrain comparison has zero wrong values, with maximum floating-depth
difference 1.1641532e-10. Nine saved paged pictures and 18 stable ordinary pictures remain
byte-identical to their pre-instancing baselines. Both forced-busy native paths also compare
byte for byte. CPU caching and batching therefore retain the existing pictures, including the
uniform path when storage upload slots are busy.

Before rebasing, the affected packages passed: worlds 94, ground 43, gpu 48, render 157, web 12,
platform 173 with six Linux-only skips, and assets 242. The 18 generated WGSL modules and layouts
validated. Deliberate faults caught unsent uploads borrowing completion, omitted spatial inventory,
ignored viewer height and merging across a changing neighbour stride; all faults were restored.

After rebasing onto joined source
`c7e94b263ca0674a1dadcf102566da0a37a5c133950ce1e54a27a88e437484e6`, the native ground suite
again passed 16 tests, and edit-check passed three. A fresh development tool passed the inspector
copy and new-3D-game proofs. Quick checks passed for all changed engine packages and both game
fixtures, and the generated API documentation was current. No timing was repeated on that later
base; the numbers retain their exact measured SHA above. Full verification remains pending CI.

## January 2027: plain terrain in Edge

The joined instance renderer still reproduced the newcomer's plain-terrain failure on both ordinary and baseline Edge devices: `ground_instances_vs / ground_fs` bound 256 bytes where the shader required 336. Ordinary `numbers` supplied 44 floats and omitted the unused material tail, although every Ground shader declares it. Supplying the full 84 floats fixes this without changing the generated shaders or the layered payload.

`tools/web/ground-layout-test.py` now discovers all 18 generated ground entries and computes their WGSL uniform layouts. It compares all 38 uniform declarations with samples from the actual CPU packers, the shared frame's driver writes and `PatchDraw.send`'s inline block. An unknown layout form or a new uniform without a packet sample fails explicitly. With the padding deliberately removed, it rejects `ground_vs`: 176 CPU bytes against a generated minimum of 336. The repair was restored and the audit passed again.

`examples/web_ground_modes` and `tools/web/ground-modes.mjs` cover ordinary and paged terrain, each with and without material layers. All eight mode/device combinations passed in isolated, muted Edge at 480 by 270. The baseline requests default limits and no optional features; the ordinary device uses the full solid pass. Every terrain picture differs from its out-of-view control at 55,723 to 55,993 pixels over 6/255, above the 1,000-pixel requirement. Layers visibly change both storage modes. Game and GPU diagnostics are empty, and completing drawing programs changes neither world nor frame count. These are correctness checks, not timing measurements. The matrix lends both families initially and leaves the unused island out of view, so it does not claim to test a family arriving late.

The final changed-package run passed 46 tests: 45 in ground and one in the fixture, including six cached verdicts. The focused ABI test failed before the repair. `baseline-prove.mjs` includes the layout audit and this eight-case matrix, with `build/web/web_ground_modes` as its default terrain delivery. Full verification remains pending CI.

## Terrain first lent during play

The initial inventory now contains only storage families actually supplied. First lending the other family requests its two colour and four near/far shadow programs through `Frame.pipeline_when_ready`. Ground asks for all six before deciding whether that family can draw; its upload still runs, and the existing terrain continues. The shared numeric-image program participates in readiness too. Ordinary-only games do not compile paged programs at startup, and paged-only games do not compile ordinary programs.

`examples/web_ground_late` contains two adjacent generated islands. Seed 2 starts ordinary and seed 1 starts paged; N adds the other without removing the first. Its controlled-driver test failed before this change and passes after. It requires exactly six new jobs, lets the two colour jobs finish while holding all four shadow jobs, and checks every picture for existing colour/shadow submissions, no new partial geometry, no problems and no unprepared misses. Releasing the shadows admits both new colour and shadow. The same audit passed twice on real offscreen Direct3D12 and saved both 480 by 270 final pictures without opening a window or sound device.

`tools/web/ground-late.mjs` holds the corresponding real WebGPU asynchronous shadow requests and counts actual submitted ground draws. All four cases passed in isolated, muted Edge:

| Device | Initial terrain | Existing colour/shadow draws while waiting | New colour/shadow draws while waiting | New colour/shadow draws after release | Changed pixels after release, over 6/255 |
| --- | --- | --- | --- | --- | --- |
| Full | Ordinary | 1 / 1 | 0 / 0 | 1 / 1 | 7,461 |
| Full | Paged | 1 / 1 | 0 / 0 | 1 / 1 | 8,224 |
| Baseline | Ordinary | 1 / 1 | 0 / 0 | 1 / 1 | 7,646 |
| Baseline | Paged | 1 / 1 | 0 / 0 | 1 / 1 | 8,224 |

Every waiting/release redraw preserves the raw world snapshot and game frame count. GPU errors, runtime exceptions and game problems are empty. The initial pipeline cache contains only the initial storage family. The baseline uses default 4/32/8 limits with no optional features and the split solid pass; the full device uses the combined pass. Initial versus waiting pictures differ by 222 to 544 edge pixels after the input step and shadow cadence, below the 1,000-pixel limit; the added island exceeds that limit in every case. The audit checks that colour and shadow are either both absent or both present throughout release. These are correctness checks, not timing measurements.

The final ground plus late-fixture run passed 47 tests. The generated uniform audit still passes all 18 entries and 38 declarations; API generation changes no public list. The baseline gate includes both the earlier eight static mode cases and these four late cases. Build `examples/web_ground_late` with the other fixtures; its delivery is the fifth optional `baseline-prove.mjs` argument and defaults to `build/web/web_ground_late`. Full verification remains pending CI.

A follow-up renderer regression found a distant-shadow cache fault that the Edge near-shadow counts did not cover. Ground listed the arriving terrain as a caster before its programs could draw. The far maps could therefore clear without it; later readiness changed no caster record. Ground now withholds caster bounds and paged accuracy notes while programs are unready. Admission then changes the caster list and triggers the normal far-map refresh.

The new test fixes the sun and camera, first settles 80 pictures of the initial terrain, then holds the other family's shadow programs for 80 pictures after its colour programs finish. After release it observes 80 more pictures and requires exactly one refresh: both distant-shadow layers clear and receive the new terrain in those same cleared layers. It also checks that the original terrain keeps drawing and no partial new family or diagnostics appear while waiting. The renderer regression and a direct accuracy-note regression both failed before their guards. The resulting ground plus fixture run passes 49 tests; after correcting the audit for reused native pass handles, all three fixture tests pass again. The expanded audit also passes both arrival orders on real offscreen Direct3D12 without a window or sound device. The earlier Edge evidence proves near-shadow readiness; the far-cache evidence is the shared renderer and Direct3D12 audit. API generation changes no files. Full verification remains pending CI.

A separate proven defect remains for the next change: after an ordinary-only first picture, the first paged terrain requests programs outside the frozen host inventory and produces an unprepared-pipeline diagnostic. This matrix keeps that transition separate from the uniform repair.
