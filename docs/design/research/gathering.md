# Gathering a large scene

Baseline: `17d0feaa1844a9ebdd35cd2b6d2a0c009760b773fdca4f03caeec9287e919dd7`.
Blood stays pinned to 0.0.27. The optimized native CPU program uses the complete
Native rendering layer stack (engine, clustered geometry, flat light, film,
rays and scene reflections), Dynamic and Outdoors, with Sim replacing the
graphics backend. A real prepared view supplies the camera and sun-shadow
looks; all 10,000 instances are visible. Timing brackets `World.gather`,
including simulator writes, and excludes command submission and other passes.
This is not a GPU-driver or frame-time measurement.

Each size has a still and a moving case. The latter moves a tenth of instances
and changes all 64 point strengths each picture. There is also one sun, hence
65 total lights in the grids. Last light uses its actual 36-instance scene and
two lights. Two independent renderer worlds alternate control/instrumented
order after 120 warm pairs, ten seconds per case, about a minute overall.
There were 665 to 213,705 pairs per case. Whole-phase timestamps are exact
brackets; instance subdivisions sample every 64th instance, rotating the
offset, and are useful for attribution rather than independent exact costs.

| Instances | Geometry | Author's model calls | Gather control | Instrumented gather | Warm allocations |
| ---: | --- | ---: | ---: | ---: | ---: |
| 36 | still | 0.00083 ms | 0.02138 ms | 0.02273 ms | 17 |
| 36 | tenth moving | 0.00085 ms | 0.02032 ms | 0.02157 ms | 17 |
| 1,000 | still | 0.02410 ms | 0.45097 ms | 0.45066 ms | 17 |
| 1,000 | tenth moving | 0.02755 ms | 0.46264 ms | 0.46763 ms | 17 |
| 10,000 | still | 0.39815 ms | 7.46821 ms | 7.09274 ms | 17 |
| 10,000 | tenth moving | 0.31289 ms | 5.70041 ms | 5.78753 ms | 17 |

The author column rebuilds the draw list with ordinary `scene.model` calls,
including its model lookup and append, using precomputed transforms and warm
capacity. It excludes game logic, transform authoring, physics and UI. It is
paid before gathering, not included in the gather columns. The still and
moving rows ran at different times on a shared machine; the still row's larger
mean is not evidence that motion improves performance. The control versus
instrumented difference also contains scheduling and frequency variation.

| Whole phase, 10,000 moving | Time |
| --- | ---: |
| Scene mapping, transform/word packing, bounds and previous transforms | 0.63056 ms |
| Lights and source-body matching | 0.21971 ms |
| Camera and near-shadow visibility/detail selection | 0.30139 ms |
| Far-shadow selection | 0.16931 ms |
| Buffer staging and copies | 4.46560 ms |
| Gather total | 5.78689 ms |

Within placement, sampled work separates scene reading and transform assembly,
world bounds, previous-transform search and remaining words. The previous
transform search is linear in this ordinary ordered scene, not a quadratic
search. The bucket setup is about 0.0894 ms of placement. The grid has no mesh
detail levels or glass, and no mirrored instances: detail sorting, glass
sorting and mirror partitioning are consequently negligible here. They must
remain covered by the complete render tests.

The dominant transfer phase contains about 2.11461 ms packing instance words
into simulated staging memory, 0.09213 ms staging visible indices, and 2.24341
ms copying staging into buffers. The simulator currently creates temporary
byte vectors and walks copied bytes individually. The renderer also uploads
every instance record and every visible index in every picture, including a
still scene. These costs explain why optimizing only transform arithmetic
would miss the target.

The implementation order is:

1. Make simulator staging and buffer copies direct, preserving byte order and
   checked behavior, and remove temporary conversion/copy allocations.
2. Keep GPU buffers for unchanged data and upload changed ranges, using the
   world's existing previous words and conservative invalidation on retries.
3. If necessary, reuse packing scratch and unchanged-instance work. Introduce
   workers only if those simple changes still miss the goals.

Each change gets its own paired before/after result and commit. Required
correctness gates are the complete render package and byte-identical Last
light night and light_check pictures. Full repository verification belongs to
CI. Profiling source and raw counters are handoff artifacts under
`.scratch/gather`.
