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
