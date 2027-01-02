# Ground pictures on steep sides

The first material follow-up changes ordinary and paged terrain together. Where the local normal
leaves the top projection, the two strongest axes supply the same author pictures. Their secondary
share vanishes as the second and third axes exchange, and normal maps use each projection's tangent
frame before blending. Physical coordinates include height and terrain scale. They are shared across
page corners, coarse geometry and arriving fine levels. No texture, sampler, varying or uniform was added.

Cached 32-cell height bounds select the original top-only program for sufficiently shallow ordinary
terrain. Geometry edits refresh that choice; unchanged loans allocate nothing. A flat paged source
uses the conservative root height range in its index, without opening a page. This conservative
classification can leave a gentle hillside on the general program, but cannot select the top program
for a steep cell. Empty material layers keep the plain program.

## First GPU comparison

These are actual Vulkan GPU timestamps for the **ground surface** group on an RTX 3090 at
**2560 by 1440**, rather than host CPU times. Each program alternates cliff1, flat1, flat2, cliff2,
cliff3, flat3. Every run warms for 50 pictures and measures 50 more. The scene, four materials and
image bytes are the same in both programs; every run has zero on-demand pipeline misses. The
cliff view fills the picture with steep canyon walls. The flat control looks straight down.

| Ground surface, ms | Original run medians | Side projection run medians | Median-run difference |
|---|---|---|---:|
| Cliffs | 0.710 / 0.685 / 0.684 | 0.849 / 0.850 / 0.854 | +0.165 |
| Flat | 0.706 / 0.701 / 0.713 | 0.702 / 0.701 / 0.704 | -0.004 |

The cliff increase is below the requested 0.3 ms. No flat increase was measured. The saved flat
albedo is byte-identical. Individual GPU samples include scheduling outliers; this comparison uses
the median of each run, and does not claim an improvement from the small negative flat difference.
[All 600 timestamps and the compiled shader identities](world-pages-materials/projection.json)
are retained. The original compiled fragment sum is `2941200784707149580`; the new general
fragment sum is `13329787328099543999`.

| View | Original | Side projection |
|---|---|---|
| Cliffs | [before](world-pages-materials/before-cliff.png) | [sides](world-pages-materials/sides-cliff.png) |
| Flat control | [before](world-pages-materials/before-flat.png) | [sides](world-pages-materials/sides-flat.png) |

The repository pictures are 1280 by 720 reductions of the 1440p captures. Timing still uses the
full 2560 by 1440 targets. The original rough-landscape evidence remains separately
in [the route report](world-pages.md). Distance sampling and its matched walking pictures follow
this slope change; no improvement to distant shadows is claimed here.

## Regressions

The native material-buffer tests read side-facing normals on positive and negative X and Z faces,
including rotated and scaled terrain, and check vertical picture variation on a 20:1 cliff.
Another test compares a whole steep plane with root-only pages, newly arrived fine pages and
settled fine pages across their shared corner. It reads albedo and normal buffers rather than
judging lighting. This runs on D3D12, Vulkan and the actual generated WGSL through wgpu-native.
The fragment still uses twelve samplers, within WebGPU's core sixteen-sampler limit. Physical
phone execution is not proven.

Forcing the original top-only ordinary shader fails the side-normal assertion (0.0526 folded-normal
error against its 0.025 allowance). Forcing only the paged top shader fails the shared-corner normal
comparison. Disabling cached top selection fails its shallow-terrain regression. Each deliberate
fault was isolated and the exact source restored afterward.

Package validation: ground and wgpu **64/64**; the complete native terrain fixture **21/21**.
The focused preparation and projection run passed **6/6** before the deliberate faults.

Build the bounded offscreen benchmark before acquiring the shared GPU turn:

```sh
blood build ground_check.projection_time.main -o projection-time
./projection-time ASSET_FOLDER OUTPUT_PREFIX
```

The asset folder is made by the rough landscape fixture's texture generator. All rendering is
silent and offscreen. Full repository verification remains pending in CI.

## Near grain and distance sampling

The next piece is source `a17f2c2d84bfd42f455e027ce65cd5150ca9457158ce076d60388e9539328c36`,
rebased on `dce4c963`. The pictures and timings below measured its pre-rebase source
`3bf9b3d956f252dec830001b5e56c85f5969f9d746918acf967f86df0082e22a`; the material shader sources,
generated binaries, sampling packets and evidence fixtures are unchanged by that rebase.
It replaces the fixed 200-texel assumption with each material image's actual dimensions. The short
pixel footprint, limited by the long footprint divided by the sampler's 16x anisotropy, selects
two physical scales eightfold apart. Their blend has a smooth slope at both ends and shares the
same sample at the next boundary. Normal and height relief weaken with the selected physical size.
The picture's mip chains still filter every sample. Colour, normal and height keep the same
offset choices; sixteen choices reduce coherent repeats without adding a sample.

Only layered fragment packets gain 32 bytes, appended to their existing material uniform. Vertex
and plain packets remain 336 bytes. No extra uniform bind, texture or sampler is needed. Reading
image dimensions allocates nothing; the empty-layer path does not call it. Generated ground
source now spans two files below Blood's 16 MiB per-file limit. Other shader banks retain their
existing stamps.

These are matched recorded states from the rough walk, rendered at 1280 by 720. The before case
uses the exact accepted side-projection fragments from `a6105e4a`; after uses the sampling piece.
The source bytes, actor place, camera and file arrivals agree. The grass remains as soft as its
author image; no engine sharpening is added to it.

| View | Accepted side projection | Actual image footprint |
|---|---|---|
| Valley | [before](world-pages-materials/valley-before.png) | [after](world-pages-materials/valley-after.png) |
| Beside the car | [before](world-pages-materials/car-before.png) | [after](world-pages-materials/car-after.png) |
| High snow | [before](world-pages-materials/snow-before.png) | [after](world-pages-materials/snow-after.png) |

[Recorded state and image identities](world-pages-materials/sampling-views.json) accompany the
pictures. There were no on-demand pipeline misses.

### A slow turn with ordinary antialiasing

The valley turns 0.0007 radians per frame for 24 consecutive 60 Hz simulation frames. These are
the default native-resolution temporal filter, its normal jitter and sharpening, with truth mode
off. Daylight keeps its physical exposure; only the lens meter's additional adjustment is fixed.
The replay's source clock stands still, so page-arrival fades are completed before comparison.
This changes no antialiasing setting. There are 480 full-size settling frames before capture.

The [lossless wall animation](world-pages-materials/turn-wall.png) contains every frame's native
320 by 144 crop at (944, 12), played at 12 fps to make the movement easier to inspect.
[All 24 crops](world-pages-materials/turn-24.png) run left to right, then top to bottom. They show
the fine right wall at one stored pixel per displayed pixel. The crop retains visible texture:
spatial luminance deviation ranges from 6.78 to 8.61 sRGB bytes. No extra distance fade was needed.

Rotation alone gives an exact camera homography, so the metric registers the same surface rays
without an approximate terrain-depth model. Bilinear sRGB luminance differences give a successive
mean of **0.629/255**, RMS **0.897/255**, and 95th percentile **1.911/255**. Across the 24 registered
frames, the 95th-percentile temporal standard deviation is **1.633/255**. The largest isolated
successive change is 11.857/255; this is a bounded view-specific check, not a claim that every pixel
is constant. [Matrices, jitter and all measurements](world-pages-materials/turn.json) are retained.

The evidence tool first refuses blank or saturated walls. Its limits are a mean successive change
below 2/255 and 95th-percentile temporal deviation below 3/255. An alternating 12-byte brightness
fault fails with a mean change of about 24/255 and temporal deviation above 12/255. A white capture
is refused before those assertions. Reproduce the analysis with:

```sh
blood build ground_check.rough_replay.main -o rough-replay
./rough-replay RECORDING 0 ASSET_FOLDER turn 449 turn
node examples/ground_check/turn-evidence.mjs turn OUTPUT_FOLDER
```

### Repeated timings after the longer warm-up

The final comparison uses the same Vulkan ground-surface GPU timestamp at 2560 by 1440. Each case
warms for **at least 300 pictures and at least two seconds**, then records 50 timestamps. Each
program alternates cliff1, flat1, flat2, cliff2, cliff3, flat3. The second outer round reverses the
program order, giving six run medians and 300 timestamps per program and surface. The shared card
turn surrounds each outer round; every case has zero on-demand pipeline misses.

| Median of six run medians, ms | Original | Accepted sides | Final sampling |
|---|---:|---:|---:|
| Cliff | 0.701856 | 0.881680 | 0.990704 |
| Flat | 0.723392 | 0.724736 | 0.747472 |

The combined cliff increase over the original is **0.288848 ms**; over accepted sides it is
0.109024 ms. Layered flat ground has a small measurable increase, not a free improvement:

| Outer program order | Original flat, ms | Final flat, ms | Difference, ms |
|---|---:|---:|---:|
| Original, sampling, sides | 0.723232 | 0.751584 | +0.028352 |
| Sides, sampling, original | 0.723552 | 0.736160 | +0.012608 |

Each value is the median of that outer round's three flat run medians. Across six flat runs,
the increase is 0.024080 ms. These controls use material layers and benefit from the new sampling;
they do not measure the empty-layer plain path, whose packets and shader are unchanged.

[All 1,800 timestamps, warm-up counts and fragment identities](world-pages-materials/sampling-time.json)
are retained. These are GPU group costs for these two views, not whole-frame or CPU costs.

### Regressions and the distant-shadow warning

The image-size test reads 128- and 512-texel GPU fixtures. A separate packet test covers rectangular
colour images, fallback to numeric maps, absent maps and allocation-free dimension reads. Restoring
200 for every dimension fails its runtime assertion. The layout check reads the real bound packets
and finds all 41 uniform declarations of 20 generated ground entries fit.

The low-sun row test follows the actual image dimensions, anisotropic footprint and eightfold
repeat lengths. It checks every repeat that fits in the visible row and keeps its original 0.600
correlation limit. A 32-texel normal witness remains physically resolved farther away than the
512-texel materials, so relief limits follow the footprint rather than distance alone. The first
sampling variant failed with 0.610 correlation at 50 m; stronger offset variation gives 0.221 at
that same lag. No correlation allowance was enlarged.

The distant terrain can still cast an imperfect shadow when the page allowance cannot hold
enough fine shapes of the hills. The engine names that limit; sharper material pictures do not
repair the shapes used for those shadows. More room for ground pages, less distance loaded ahead,
or a bake with smaller height errors can help. The car and high-snow views have not been compared
against fine shadow casters, and very low sunlight is outside this proof.

The valley still names a conservative far-shadow bound of 95.34 texels. A diagnostic replaces
only distant casters with a bounded 4096-cell fine reference, keeping the visible streamed surface.
Against that reference, the earlier accepted valley changes 346 of 921,600 pixels, only nine by
more than 6/255 (mean 0.000403/255, worst 11/255). Raising only those reference casters by 128 m
changes 193,406 pixels, 175,280 by more than 6/255, proving the substitution reaches the picture.
This delimits that warning in that one view; it does not repair or disprove the general bound, and
the car and snow warnings remain. Physical phone execution and full repository CI are unproven.

Final package validation on rebased `a17f2c2d`: **ground 54/54**, **wgpu 12/12**, and
**ground_check 23/23**. The first two were one combined 66-test invocation, with 50 executed and
16 unchanged cached verdicts; all 23 fixture tests executed. No whole-repository verification ran.
