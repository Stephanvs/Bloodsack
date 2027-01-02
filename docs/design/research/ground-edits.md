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

Native tests read the actual edited shader's border heights, normals, holes and painted coverage
on Direct3D12 and Vulkan. Motion readback sees the one-picture history rejection and then ordinary
history. Rays match ordinary terrain across the corner; paint preserves exact collision bytes;
a resting rider rises across all four pages and falls through a subsequent hole. At low sun an
off-camera queued hill changes actual shadow pixels on both backends, and its queued hole removes
the shadow after a complete scheduled far-map round. The checked sun direction has a height of
about sixteen degrees, within the existing fifteen-degree caster-selection assumption.

The simulated upload test checks every atlas byte, parent bounds and shadow identity, then holds
the whole old publication while its fence is busy. Final rebased results and deliberate-fault
checks are recorded with the handover. Full repository verification remains for CI.

## Processor cost

The silent release fixture reports enqueue/commit, collision refresh and solver time separately.
Each sample is one whole fixed step on flat 256-cell terrain, alternating positive and negative
0.02-metre strokes at its four-page corner. The initial collision cache is outside the interval;
the first reduction-cache build remains in the first brush sample. Ordinary and paged cases use
the same fixture and builder, in ordinary/paged/paged/ordinary order, fifty samples per run.

Preliminary rectangle medians on Blood 0.0.30 were 0.433 / 0.584 ms for a 6 m paged stroke alone
and 3.198 / 3.948 ms for its complete step, beside ordinary 2.667 / 3.139 ms. The 38 m stroke alone
was 1.457 / 1.499 ms, with complete steps 9.509 / 9.569 ms beside ordinary 8.227 / 8.069 ms.
The original paged 6 m step was about 27 ms, including about 15 ms of page regeneration.
Collision is now the main cost. These shared-computer observations are not hard frame deadlines.

The no-edit release fixture compares the joined read-only engine with writable pages using
identical code: follow and a fixed step, with one resting body. Each run warms 8,192 steps and
measures 65,536. It reports allocations, source capacities, source identity, solver digest and
diagnostics as well as time. Final matched values are recorded after the dormant-path check.
