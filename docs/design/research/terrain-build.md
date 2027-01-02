# Terrain collision builds

The 2027-01-02 brush profile found two separate costs. A six metre brush at a four-page
corner spent about 15 ms regenerating paged payloads. Ordinary terrain spent about 12 ms
rebuilding collision too. The shared collision builder is delivered first; incremental
paged rectangles remain separate work.

## The shared builder

A 32-cell height grid supplies its vertex identities and its six possible vertex neighbours.
The new builder uses those indices directly, preserves the original diagonal, vertex and
triangle order, and reads one cell beyond each chunk to derive identical contact folds.
Tiny or collapsed geometry falls back to the original generic builder.

Previously `Mesh.from_indices` built a BVH over all halo triangles. `ground_mesh` then
discarded the halo triangles and built another BVH over the core. The first tree was never
queried. Only its halo topology was needed for folds and corner directions. The new path
builds the final tree once.

The common static BVH now partitions its item indices at the median instead of sorting
and copying a vector at every internal node. The axis, median, triangle-index tie break,
child sets, node order and traversal order match the old fully sorted builder. Selection
has at most 64 passes before the standard library's bounded slice sort takes over. It
does not allocate once per node. Equal, sorted, reverse, repeated and degenerate centres
are tested. A box coordinate containing both positive and negative zero uses the old full
sort order at each level, preserving even the signs of zero in reduced bounds.

Retaining a previous tree's shape was rejected: the heap oracle detected changed results,
and a rebuild after restore would forget that historical shape. A spatial tree independent
of heights was also rejected when a hull's raw contact set changed. The chosen tree derives
only from present geometry and preserves existing contact order.

## Evidence

Release builds use `std.time.Timer`, with 50 whole fixed ticks per brush case, alternating
positive and negative 0.02-metre raises at (128,128) on a flat 256-cell terrain. Each sample
includes the ordinary brush, collision refresh and a fixed step. The initial cache build
is outside the interval. Each case runs before, after, after, before; timings are
observations on a shared computer, not frame-time guarantees.

Blood 0.0.30 built the final after fixture at source
`f9afa1e341d6bb54314df3911c10a4f2e16f01d158f370c0772d344cd2b6b5d1`, based on
`81c951c462b06dc0336cbc47adafeaed60b071672b98f30be9cb18cb4aa3517d`.
The before binary uses the generic ground builder and fully sorted tree from
`fb346d0a90f71310eb27a399de020006b498101bf5ed6f0a90f61ced67bc8b2d` with
the same fixture. [Raw runs](terrain-build.json) include all timings and state digests.

| Radius | Old median, ms | New median, ms | New observed maximum, ms |
|---|---:|---:|---:|
| 6 m | 11.144 / 11.111 | 2.777 / 2.369 | 10.907 / 4.075 |
| 38 m | 33.379 / 31.071 | 7.572 / 7.638 | 13.415 / 18.857 |

An earlier matched round before the signed-zero edge-case repair measured 7.343 / 10.174 ms
before and 2.426 / 2.456 ms after for the 6 m brush; the 38 m brush measured 29.492 / 29.451 ms
before and 7.256 / 7.325 ms after. Earlier profiling saw 12.047 to 12.230 ms for the old
6 m brush. Shared-machine outliers remain visible in the maxima: this is a throughput
improvement, not proof of a deadline for every step.

Query cases warm up for 8,192 steps. Rays take 8,192 samples of 64 rays each; mover,
car and heap each take 65,536 samples. The same before, after, after, before order gives
the following medians in milliseconds per sample:

| Case | Old | New |
|---|---:|---:|
| 64 rays | 0.0380 / 0.0373 | 0.0382 / 0.0382 |
| Walking mover | 0.0098 / 0.0097 | 0.0094 / 0.0094 |
| Driving car | 0.0178 / 0.0189 | 0.0174 / 0.0166 |
| 27-box heap | 0.0303 / 0.0286 | 0.0284 / 0.0288 |

Every before and after run has the same body-state digest and query checksum for its
case. Query traversal is unchanged, so the small timing differences are not evidence
of a query improvement.

The preserved full-sort oracle compares 96 flat, rough, cliff and holed chunks at world
edges and corners, at three scales. It checks every vertex, adjacency list, triangle,
normal, fold, BVH node and intersecting leaf. Another 900 random convex probes compare
the exact contact feature, point, normal and depth bit sets. A heap edited in several
strokes is saved, restored into a fresh space, given freshly rebuilt terrain and continued
with the same body-state digest. Broken index ties and a removed border fold make these
tests fail.

Across nine interior, edge, corner and flat/rough/holed cases, maximum retained bytes per
chunk fall from 466,944 to 450,412. The new builder allocates at most 718,336 bytes including
64 bytes of allocator slack for each of its 38 allocations. The existing 480 KiB retained
chunk and 7 MiB builder allowances stay unchanged.

The checked-in `ground_check.terrain_queries.main` release entry measures these cases
without paged editing. Query cases assert actual ground contacts, grounded wheels or a
grounded mover as appropriate. Eight focused tests pass, including ordinary meshes with
duplicate vertices and degenerate triangles. Rebased package results are 290/290 in
`engine/phys3` and 77/77 in `examples/phys3_check`.
The focused cases are included in those 290. Reversing the triangle-index tie breaks
four focused tests; removing the east border fold breaks three. Exact bound-bit checks
also caught the missing signed-zero sort path before its repair.

## Contact-order defect, repaired separately

A hull over rough ground produces 12 raw contact spots with a flat spatial traversal and
9 with the current geometry-sorted traversal. The retained witness is seed 91517, terrain
pattern 1, probe 179 in `terrain_grid_tests.blood`. Both traversals visit the same triangles
with the same folds. `ground.blood` keeps at most twelve `Doubt` records for contacts that
another triangle may suppress; that cap was a possible cause, not a confirmed diagnosis.
The later [contact-order repair](ground-contact-order.md) finds only six doubtful groups in
this witness. Reverse-order suppression, rather than overflow, caused its difference. It tests
all groups against the untouched contact set, processes overflow and gives contact reduction
a stable geometry order. The builder change above still preserves its original traversal.

Full repository verification remains for CI. No drawing or audio device is needed for
the builder and query measurements.
