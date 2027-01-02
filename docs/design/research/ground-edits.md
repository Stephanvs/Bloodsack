# Atomic edits in paged ground

Part A changes the current run and its checkpoints. Desktop and browser overlay transactions
are separate deliveries. Source files and their directory remain immutable.

## Author calls and commit boundary

`source.edit(x, z, radius, worlds.Brush.Raise(-2.0))`, `dig_hole`, `paint` and `paint_weights`
only queue requests. Each returns a ticket for `edit_status`: Waiting, Done, Refused or Expired.
An update request is safe even when the frame has no fixed tick. Polling never reapplies it.

`phys.stand_on_pages(mut land, transform)` commits ready requests before lending any fine
collision. A game without physics writes `land.finish_edits(mut cx)` in fixed_update. The
forgotten-call diagnostic names both forms once, while a correct waiting source stays quiet.

The FIFO holds at the first unread dependency. A call accepts at most 128 page-brush applications
and 64 distinct replacement pages. It reserves the complete old/new transaction before allocating;
the 64-ticket request queue and 64-result window stay bounded. Ready front strokes read preceding
strokes' staged fine data. Each Smooth reads one whole immutable stroke input, including its
neighbours. Parent rectangles are united and regenerated once per ready batch.

## Work and ownership

Unchanged wire bytes are copied. Only touched samples are validated and recomputed. Lazy 8 by 8
blocks reduce bounds and mixed-hole flags; parent blocks retain fine-detail interpolation errors.
The earliest sample index preserves signed-zero bound bits. A reduction cache is below 16 KiB per
page and is charged under a fixed edit allowance. It is absent before editing, omitted from saved
state, rebuilt from checked bytes after restore, and omitted from drawing copies. Resident page
records and their wire format retain their original sizes.

The immutable wire header contains the validated payload checksum. Its small identity invalidates
reused reductions, including when a page is replaced. Each final revised page computes its whole
wire checksum once; publication reuses that value. Coarse edits require their fine children and
refuse the finest-page method rather than silently discarding their error bounds.

Parents borrow their sixteen core and halo children; no child payload is copied. Geometry-only
chunk marks read validated height and hole words directly. Only intersecting chunks are checked,
and only changed live collision meshes rebuild. Paint changes no collision bytes. Every changed
live chunk is ready before the solver or a ray query can run. Initial streaming keeps its existing
two-build pacing and safe holds.

Drawing retains published bounds and shadow identities while a fenced upload is busy. Changed
payloads and the complete mapping table enter one command submission. Unchanged payloads stay in
the atlas. Changed pages reject old picture history for one picture; following pictures use the
ordinary history path. Distant maps finish their existing round and blend before showing the new
casters; edits do not restart those maps every picture.

Dirty pages never evict their last copy. The union of body pins, viewer centres, dependencies and
dirty pages remains within 384 slots. Further edits refuse by name when it cannot fit. This is
bounded current-run retention, not persistent saving or an unlimited explored-world checkpoint.
The saved stream shape is 5; older shapes are refused before reading their different layout.

## Correctness evidence

The full page generator and parent builder remain the exact wire-byte oracle. Tests exercise
interior, edge and four-page-corner Raise, Level, Smooth, holes, paint and weights, with removed
extrema and signed zero. Sixty-four random rectangle revisions bound callback work by rectangle
area. Eight five-stroke batches cross several parent levels; twenty overlapping craters publish
once and keep ordinary terrain's brush order and complete parent bytes.

The queue tests include delayed and failed reads, FIFO, refusal before publication, expiration,
missing commits, an update request checkpointed before its first fixed tick, exact replay, and
continued smoothing after a warm-cache checkpoint. Cache replacements publish only with the whole
accepted batch.

Both outer world corners compare with ordinary terrain too. Different source branches at the same
edit count have different collision identities; actual rays follow a replaced branch. A stroke and
an authored placement move unchanged live chunks in the same call. An out-of-world no-op at the
front of a ready batch retains the following real stroke's upload reservation.

Native tests read the actual edited shader's border heights, normals, holes and painted coverage
on Direct3D12 and Vulkan. Motion readback sees the one-picture history rejection and then ordinary
history. Rays match ordinary terrain across the corner; paint preserves exact collision bytes;
a resting rider rises across all four pages and falls through a subsequent hole. At low sun an
off-camera queued hill changes actual shadow pixels on both backends, and its queued hole removes
the shadow after a complete scheduled far-map round. The checked sun direction has a height of
about sixteen degrees, within the existing fifteen-degree caster-selection assumption.

The simulated upload test checks every atlas byte, parent bounds and shadow identity, then holds
the whole old publication while its fence is busy. Before editing, its publication ledger and edit
staging remain empty. Final focused results are 33/33 CPU oracles and existing paged-physics checks,
plus 6/6 native integration checks. Eight deliberate faults are caught: stale bounds (two tests),
stale parent errors, wrong smoothing input, early fence publication, aliased branch revisions,
lost saved queues (three tests), missing picture-history rejection and missing cache invalidation.
Full repository verification remains for CI.

## Processor cost

The silent release fixture reports enqueue/commit, collision refresh and solver time separately.
Each sample is one whole fixed step on flat 256-cell terrain, alternating positive and negative
0.02-metre strokes at its four-page corner. The initial collision cache is outside the interval;
the first reduction-cache build remains in the first brush sample. Ordinary and paged cases use
the same fixture and builder, in ordinary/paged/paged/ordinary order, fifty samples per run.

Measured game source is
`f152414c27e5e1f8bc1bd4a33347652a83cd3728cf1f7b09410513e2c9cfce6c`, based on
`241f7c2d81fd75238373cd454f80591d57f17d07d00a990c09a9fe6f300cce7a`, with Blood 0.0.30.
[Raw samples, stage times and cold steps](ground-edits.json) retain the complete observations.

| Radius | Ordinary stroke, ms | Paged stroke, ms | Ordinary whole step, ms | Paged whole step, ms | Paged observed maximum, ms |
|---|---:|---:|---:|---:|---:|
| 6 m | 0.0508 / 0.0482 | 0.4765 / 0.2770 | 2.5939 / 2.4188 | 3.7732 / 2.2065 | 6.8396 / 3.8895 |
| 38 m | 0.3074 / 0.2888 | 1.4643 / 1.0518 | 7.8442 / 7.7315 | 9.0743 / 6.4905 | 12.4826 / 10.2239 |

The first paged steps, including cold reductions, are 4.0087 / 3.0581 ms for 6 m and
7.5458 / 10.2239 ms for 38 m. The original paged 6 m step was about 27 ms, including about
15 ms of page regeneration. Collision is now the main cost. These shared-computer observations
are not hard frame deadlines; a lower paged sample does not establish that it is faster than
ordinary terrain.

The no-edit release fixture compares the joined read-only engine with writable pages using
identical code: follow and a fixed step, with one resting body. Each run warms 8,192 steps and
measures 65,536. It reports allocations, source capacities, source identity, solver digest and
diagnostics as well as time. Ordinary before/after/after/before and reversed balanced order give
four runs per version. Before medians are 10.3, 10.0, 10.2 and 10.2 microseconds; after medians
are 9.5, 10.1, 10.6 and 10.3. The median of run medians is 10.2 microseconds for both versions.
Every run has the same 1,223,512 source bytes, source identity, solver digest, zero diagnostics
and 131,072 allocations (the existing two per complete update). There are no added allocations
or capacities in this fixture and no measured whole-step increase. Raw stage times and scheduler
outliers remain available; instruction-level identity and a general GPU-time bound are not claimed.
