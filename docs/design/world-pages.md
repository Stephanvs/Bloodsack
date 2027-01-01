# Terrain and tiles larger than memory

Plan and implementation record, 2027-01-01. Initial source audit:
`31321a2c19656c3894f391d3b530431b3d785199f7373f7dbab52d3f09fec478`.
The CPU file format, offline builders, validation and source cache are implemented. Drawing,
collision and the finished walking proof remain separate parts; their numbers below are estimates.

## The CPU piece

The single wire-format implementation is in `assets`, beside the other baked formats. Offline
page functions use `assets.GroundBuild`, `assets.GroundKey` and `assets.GroundPage`. The optional
`worlds` package owns the live stream and depends on `assets`; the tool does not depend on `worlds`.
This keeps `sack new`'s copied tool complete without adding an unrequested gameplay package.

`sack terrain` builds finest pages from an author's pure page function or a height picture, then
derives parents from at most sixteen child pages at a time. Pictures may be 16-bit binary PGM or
little-endian `.r16`/`.raw`; the latter infer an exact square or accept `--width` and `--height`.
`--low` and `--high` give metres in either picture format. Row segments are read without a complete
raster. PNG refusals name both supported exports. The new index is committed after checksum,
parent and border validation. Immutable page names include their content checksum. Old revisions
are kept, not deleted. `sack check` validates the sources in assets; `sack bake` copies their files
one at a time instead of loading the world into the asset store.

`worlds.GroundStream.open(path)` uses 384 MiB by default; `GroundStream.with(path, limit: ..,
prefetch: ..)` changes it. `w.land.follow(mut cx, w.transform, [player_place])` is the one update call for a store,
with world-space player places. A single component takes source-local places instead. Custom CPU hosts can use `look`, `take_wants` and `supply`. The cache owns
at most 288 slots and four requests. A cancelled, sent request retains its reservation until its
answer is drained. Foreign requests are named; stale and duplicate replies cannot adopt data.

Each page has an exact 187,008-byte backing array. Runtime index entries use an exact filled
array, including after snapshot restore: `with_capacity(85)` actually reserved 96 entries on the
tested compiler. Fixed, checked table and string reservations keep admission independent of
32- or 64-bit struct layout. Each request reserves three maximum buffers for host delivery,
transfer and adoption. Desktop, browser and headless hosts enforce the requested file length
before taking its complete body. These are source-capacity guarantees; complete rendering and
collision accounting is for the next parts. No walking or frame-time result is claimed here.

The first fixed step runs before update. It holds cold without an omission error. A missing
follow is named once at the first step after update had an opportunity to call it; a correct
game keeps no such diagnostic while its first data arrives late.

## Page request order and idle update cost

Selection first asks for the root cover and the nearest page centres. After the root is resident,
finer centres and rings precede equally distant coarse ones. Requests within each level increase
in squared distance from a viewer's page; ties use level, row and column, independent of reply order.
The exact viewer page keys are retained in a fixed array. With no changed key and no answer,
`look` returns before building or comparing goals. Answers and retries wake it. The new arrays
and their exact restored capacities are included in source accounting.

The CPU fixture [ground_follow_check](../../examples/ground_follow_check/) measures complete
`follow` calls with a 16.384 km directory, 266 goals and four stalled page reads. It writes no
page files and generates no page bodies. The viewer moves inside one page. Four process pairs
run in AB, BA, AB, BA order on a shared Windows x64 machine. Each process warms 32 calls, then
measures eight batches of 256 calls: **8,192 measured calls per version**. The baseline is
`3a1bbdf41b6e125de6ee890fe5a456c20e70111fc7832d5bb4f2d6fa8264c8ff`.
The optimized `ground_stream.blood` blob is
`919d6c17d54df16da2cb25b8769ffb01baf9fcd4b164df7d30858605ab5739c6`.

| Complete follow call | Median batch mean | Range of batch means |
|---|---:|---:|
| Before | 148.513 microseconds | 94.630 to 197.071 |
| After | 1.036 microseconds | 0.771 to 1.439 |

[Raw samples](ground-follow-times.json) retain the nanoseconds per call for every batch. This
is a waiting-source CPU result, not a fully resident world or a graphics/frame-time claim.
The idle test does 100 unchanged-page selections without another selection epoch or allocation.
It also checks an answer, a page crossing and a retry. Removing the early return or reversing
nearest-first order makes the corresponding new test fail; both deliberate faults were restored.

The focused CPU acceptance run has 20 passing format, cache, import, validation and bake tests.
It generates the 85 pages of a logical 1.024 km world only when requested, walks 32 positions
under a 3 MiB test limit, and answers each batch in reverse order. A separate 37-test reader run
checks bounded copies and a host that refuses all directory listing. The tests exposed and fixed
rounding both in restored page buffers (262,144 instead of 187,008 bytes) and in a 1,000-byte
host read (1,024 bytes). Four deliberate faults each fail their named test: removing cancelled-read
room, removing the follow warning, skipping a page checksum and reversing raw byte order.
The actual function command also builds one page through its generated entry without starting
the game. These are correctness and capacity checks, not timing samples. Browser JavaScript
fetch checks run in memory; no browser walking result is claimed.

Start with file-backed terrain pages, local collision and one budget for their complete lifetime.
Keep the present CDLOD patches. Add tile pages through the same file and save seam after the terrain
crossing works. Do not extend entity sleeping into a second paging system: an attic still holds
everything it has seen. Navigation across unloaded land is a later, separate piece.

## What exists

| Part | Already works in pieces | Still held or done as a whole |
|---|---|---|
| [Entity streaming](../../engine/worlds/stream.blood) | Cells wake and sleep under an entity budget; ids and changed components survive; an optional 64-bit origin moves by cells | The complete baked level, placements, ids and cell list; sleeping components stay in another world in RAM. Each stream step considers every cell |
| [Terrain](../../engine/worlds/terrain.blood) | Changes, bounds and content stamps per 32-cell tile; holes, four painted weights, rays and saves | All heights, holes, paint and optional mixes. `Terrain.new` accepts at most 8,192 cells per side. Saving serializes the whole terrain |
| [Ground drawing](../../engine/ground/ground.blood) | Fixed quadtree patches, culling, morphs, changed-row uploads and local history rejection | A full terrain clone, packed CPU data and a GPU buffer per terrain entity. A new entity creates and uploads everything in one frame |
| [Ground collision](../../engine/phys3/terrain.blood) | Independent 32-cell meshes; stamps skip unchanged chunks; removed chunks release mesh contents and reuse slots | `stand_on` visits and initially builds every chunk supplied. Each mesh keeps points, expanded triangles, adjacency and a BVH, not just heights |
| [Tiles](../../engine/worlds/tiles.blood) | Sparse 32 by 32 chunks; camera-bounded drawing; `chunk_boxes` for collision | Chunks never leave their layer, even after becoming empty. Saving keeps all layers. Whole-map outlines join neighboring cells. Missing currently means empty |
| [Navigation](../../engine/nav/level.blood) | Rebuild queues, tiled voxel work, border stitching and stable polygon stamps | The original soup or dense grid and the complete mesh. Grid search scratch alone is 16 bytes per cell; flow fields add another 12 |
| [Asset streaming example](../../examples/stream_check/flight_tests.blood) | One limit for source, arriving data, GPU data and deferred frees; incremental upload; late-answer checks | This is model/texture streaming in its own rig. Its test prebuilds all fake files in RAM. It does not page terrain or tiles |

`Terrain.holes` uses **one byte per cell**; the misleading one-bit comment is corrected. With all painted
weights, a 128-cell terrain has 165,380 bytes of array payload: 66,564 heights, 16,384 holes,
16,384 paint, 65,536 mixes and 512 tile metadata. Headers, capacities and material descriptions
are additional. Loading several of these as ordinary terrain entities is a useful oracle, but
does not solve initial upload cost, collision work or page seams.

The host already reads whole files asynchronously and records their answers in later frames:
[Files](../../engine/sack/files.blood), [desktop reader](../../engine/platform/reader.blood),
[browser host](../../engine/web/host.mjs). Reuse that transport shape and the asset store's room
reservation, request generations and deferred GPU frees. A page is a small separate file, not a
range in one giant file. `assets.Bytes` can carry it, but decoding terrain, adopting it, constructing
collision and saving edits need their own bounded work and accounting.

## First walking world

Use 128 by 128 fine pages, each **128 metres square with one-metre cells**. The resulting world is
16.384 by 16.384 km. Keys use signed integers, but a version-one source starts at zero; a negative
query is `Outside`, not a missing or empty page.
The offline builder consumes one page or source window at a time, never an oversized `Terrain`.

Build a hierarchy with two-times spacing at each parent: 1, 2, 4, 8, 16, 32, 64 and 128 metres.
Every parent sample is the same sample as its corresponding child vertex. Keep conservative
height ranges, hole summaries and geometric error bounds. A 32-byte index entry
for each of the 21,845 nodes costs 699,040 bytes, plus its 64-byte header. Paths follow from page keys and checksums.
There is no full fine height or paint array in the index.

At each level, prefetch at most a 7 by 7 square around the player, clamped to the world. That is
49 pages at each of the first five levels, then 16, 4 and 1: **266 pages** at most for this world.
Use the inner 5 by 5 fine pages for the fine view; parents cover the distance. Traverse one global
quadtree and draw each area once. Never draw complete parent and child terrains on top of each other.
This leaves at least 128 metres between the fine-view boundary and its prefetch boundary.

The page carries a one-cell halo: 131 by 131 heights and 130 by 130 cell values. Each cell has a
two-byte count of open finest cells, a paint byte and four weight bytes. Exact counts cover all
eight levels; recursively taking majority booleans would lose information. The uncompressed
payload is 186,944 bytes; a 64-byte header makes a **187,008-byte file**. That is also the exact
retained source buffer capacity. The proposed packed ground buffer is 223,688 bytes: halo
heights, the core hole pyramid, history flags and halo weights. Drawing has not measured it yet.

Initially allow the present renderer's copies rather than make shared mutable storage a prerequisite:
source data, its retained clone, packed CPU data and GPU data would total **821,392 bytes per page**.
The 266-page set would be 218,490,272 bytes. A cap of 288 slots, including versions still used by submitted
frames, would be 236,560,896 bytes, about 225.6 MiB. Further requests wait for room; replacing a page reserves
both versions first. Extra shadow or body pins compete for this same cap.

Proposed default accounting limit for streamed world data:

| Reserved use | MiB |
|---|---:|
| Page payloads, including retained and GPU copies and retiring versions | 226 |
| Terrain collision, its capacities and one mesh builder | 96 |
| Encoded files, decode scratch, queued writes and all in-flight staging | 32 |
| Dirty transaction copies | 16 |
| Index, bounds, queues and other bookkeeping | 8 |
| Headroom | 6 |
| **Total** | **384** |

Charge actual allocation capacities and in-flight host bytes, not just live elements. This limit
does not describe the complete game process: frame targets, ordinary game bodies, shared material
images and other assets still have their own costs. A smaller source format or removing the retained
clone can lower the default later, after measurement.

Collision follows **32-metre chunks**, independently of visual pages: a 9 by 9 needed square and
an 11 by 11 prepared square, at most **121 meshes** before additional body pins. A full inner mesh
has 2,048 triangles. Assuming a 108-byte expanded triangle, its arrays total about 450,368 bytes,
or 0.43 MiB; 121 total about 52 MiB. Enum layout, spare capacity, deduplication maps and construction
scratch are unmeasured, hence the larger reservation. Do not run current `stand_on` on all 266 pages.

For the first proof, bound walking speed at 8 m/s, host page delivery at two seconds and throughput
at 8 MiB/s. A simultaneous diagonal page crossing requests at most 13 fine files, about 2.32 MiB.
The 128-metre fine prefetch guard gives 16 seconds. Start with one decoded page, at most 1 MiB of
GPU copies and two new collision chunks per frame, with deterministic work counts. Constructing one
chunk may itself be too long: measure that before choosing the final unit. No elapsed-clock budget
decides a simulation result. Logical page adoption uses recorded file input and fixed work counts;
GPU residency affects drawing, never whether a physics step advances. Startup has a loading page
and is not included in the walking promise.

These are acceptance conditions to prove, not a guarantee about arbitrary disks, teleports, speeds,
mountains or numbers of players. An unavailable required page holds movement at the last safe place
and reports its key; the frame never waits synchronously for storage. Multiple viewers take a union
of requirements. When it cannot fit, report what needs room; never average viewers into one center.

## Borders, distant views and shadows

Page boundaries need work before a crossing can be called complete. Both sides use one canonical
owner for each shared height, matching halo revisions, global material/noise coordinates and one
viewer-above-ground value. Global grid parity and the same morph ranges must agree across pages
and parent levels. Normals and weight interpolation read the halo. A parent replaces its children
only at a valid morph boundary. A change cuts temporal history only over its affected footprint.

[Distant sun maps](../../engine/render/far.blood) receive over 250 and 800 metres and start up to
**3,360 metres toward the sun**. Nearby fine pages do not cover their casters. Give shadow looks
their own page requests, chosen by the stored error bound against the existing texel error allowance,
and reserve their lifetime before a map round starts. Cache residency alone must not change the
caster mark; actual geometry and committed edits do. Keep stable page ordering. A changed or absent
caster invalidates the appropriate old map rather than leaving its shadow behind.

The 266 pages are the costed visual set, **not proof that accurate distant shadows fit every terrain**.
A coarse overview alone is not equivalent to today's finest-grid ground shadow. If additional
casters cannot fit the 288 slots, name that failure. Do not silently drop hills, add fog or relax the
shadow tolerance. A separate low-sun fixture must prove this part; otherwise the first handoff must
explicitly exclude a general distant-shadow claim. It is the largest unresolved sizing question.

## What an author writes

Proposed names, following the current terrain store and `Transform3` pattern. Put one
`worlds.GroundStream.open("valley/land.ground-index")` component in `w.land` instead of `worlds.Terrain`.
The normal hooks then add these lines; existing physics and rendering setup stays beside them.
Only `follow` is implemented in the CPU piece; the other two keep the ordinary terrain names:

```blood
// update: file work also goes on behind the loading page.
w.land.follow(mut cx, w.transform, [player_place])
// fixed_update, before the existing phys3.step call, in the collision piece:
w.phys.stand_on(w.land, w.transform)
// The existing play_with callback:
ground.show(w.land, w.transform)
```

The physics adapter must record body pins and holds before the step. The terrain entity still
owns its collision, so contact events have an ordinary entity id. Put only the paged-source and
chunk-query traits needed by physics in `sack`, beside `HeightGround`; keep physics independent of
`worlds` and both independent of the window. No new Windows call belongs here.

`sample` distinguishes `Ready`, `Waiting`, `Outside` and `Failed`. A pending height is never zero,
an unloaded tile never known empty, and unknown navigation never walkable. Wrong kind, dimensions,
spacing, nonfinite heights, inconsistent borders, oversized files, an unsupported transform, omitted
exchange, stale or foreign handles, and budgets smaller than the required set are named with the
source path or page key and what to change. Validate before mutating live state. `problems()` feeds
the normal diagnostics, and `sack check` validates the index and referenced pages one at a time.

## Bodies, digging and saving

Every enabled body's swept bounds and its contact/joint group pin the fine collision it needs,
including sleeping bodies. Include movers and bodies added directly to `Space`; a camera is not
the only reason for a page to stay. When required data is late, hold the complete affected group
at its last safe pose before solving, keep its colliders, velocity and joint state, and resume
without an impulse. Never remove the ground first. Disabled bodies keep their explicit off state.
Too many distant live bodies can exhaust pins; report that rather than evict beneath them.

The first piece pages geography, not arbitrary entity components. Existing `Attic` remains an
in-memory sleep mechanism. Automatic disk eviction of a crate's game-specific state needs an explicit
later entity-page contract; it is not supplied by `Body.enabled = false`. Freezing must not keep
unbounded newly explored actors or terrain alive under another name.

A brush first reserves all touched pages, neighboring halos and required parent updates. If they
are not ready it returns one pending edit token, without a partial stroke; polling never reapplies
the stroke. Commit once at a fixed tick. Update geometry, contact folds, riders, bounds, paint,
history, navigation dirtiness and shadow revisions together as applicable. Painting alone must not
rebuild collision. Refuse an edit that cannot fit before changing anything.

Current [Save](../../engine/sack/devices.blood) retains all key/value text, and the desktop rewrites
one complete JSON file. The browser does the same through localStorage; its save export accepts at
most 2 MiB. A save key per explored page therefore does not bound memory and is not the page store.

Add asynchronous, size-limited page read/write requests through frame input/output, with request
generations and acknowledgements. Source files stay under the asset root; writable overlays stay
under the game's save root. Reject an oversized read before allocating the body, also in browser
fetch. Desktop writes immutable page revisions and atomically commits a small transaction root;
the browser uses one IndexedDB transaction with explicit quota errors. Tests use an in-memory host.
Games without paging start no worker, request or storage access for it.

Persist dirty pages before evicting their last copy. Acknowledging an old revision never cleans a
new edit. A cross-border stroke has one commit record, so a failed write or crash leaves its whole
old or whole new state. Keep canonical values on disk and regenerate derived halos. Bound dirty
copies and write queues; a stalled or full disk eventually refuses further edits without losing
accepted ones. Preserve the last committed checkpoint and report any uncommitted edits on failure.

Snapshots record a versioned source index, the committed overlay root, resident simulation page
keys and revisions, pending edits and their generations, not the entire explored world. Immutable
old roots remain available for restore. Replays record page replies and commit acknowledgements as
input. Restoring an old snapshot must not read later edits from an overwritten overlay or accept
a stale job reply.
The new collision adapter saves page references and stable cache slots instead of expanded ground
meshes. Restore brings back the required pages and rebuilds those caches before advancing game time.
Pending edit bytes and snapshot scratch count under the limit too. Incremental checkpoint encoding,
or a named refusal before allocation, is needed if one whole snapshot does not fit; today's complete
`Part` serialization is not a bounded page-save implementation.

## Tiles and navigation

Reuse the page transport and transaction rules for `worlds.TileStream`. Keep the existing 32-cell
chunks; add move-in/move-out operations that release their cells and repair the layer index.
A 32 by 32 chunk is 4,096 bytes per layer. Bundle 4 by 4 chunks in a 128-cell file: 65,536 bytes
per layer, or 67,600 with a one-cell halo. Share the tile set once. At one-metre square cells this
is the same 128-metre page size; other grids have different physical extents.

For the first tile piece, support square grids and name unsupported layouts rather than changing
ordinary `TileMap`. Camera requirements include the existing standing-tile shadow margin and each
layer's parallax. Update collision only for changed chunks, with ghost neighbors at chain ends so
a rolling body does not catch on page edges. Keep cell transforms, animation and draw ordering.
Cross-page auto-tiling and edits use the same transaction. An absent sparse page known by the index
to be empty differs from an unread page.

Do not turn 16 km into one `nav.Grid`, soup or mesh. Local navigation can use a bounded loaded
window and existing tile rebuilds, but attaching/detaching pages and polygon generations still need
an adapter. Until that exists, a streamed-ground navigation request is refused by name. A later
portal graph can plan between pages and request local routes. Distant pathfinding, crowds and an
unlimited population of persistent actors are outside the first walking-terrain piece.

## Order and proof

1. **Read-only terrain crossing:** bounded page transport and cache, offline hierarchy and checks,
   shared borders and global LOD, paced uploads, local collision and body holds. A silent, offscreen
   walking fixture traverses page edges and corners. Hand this over before writable terrain.
2. **Writable terrain:** atomic brushes, bounded overlay writes, crash/restore/replay tests, riders
   and revision propagation. Use the same interfaces on desktop and browser; do not copy all pages
   into the current JSON save. Prove or explicitly delimit the low-sun shadow case before claiming
   general outdoor support.
3. **Square tile pages:** the same loader and saves, chunk release, halo-aware collision and drawing.
   Navigation page attachment and long routes follow separately.

Small acceptance tests must read actual data and detect deliberate faults: a fake drive generates
only requested pages, with total logical content larger than the cache; delayed, reordered, failed,
oversized and stale replies cannot leak or exceed reservations. A long logical walk, reversals,
diagonal crossings and two separated viewers check occupancy, required pages and content. Compare
a small paged terrain with one monolithic oracle at every border for heights, holes, paint, normals,
LOD vertices and collision sweeps. Exercise a resting crate, a fast body, a joint crossing a border,
a digging rider and an edit spanning four pages. Inject write failures at each transaction stage,
then reopen and restore older checkpoints. These are future tests, not results from this audit.

For execution, begin with a small subset and the CPU meter, then one short native route and browser
recovery. Repeat timings in alternating baseline/page order under the card lock; report cold load
apart from steady frames, frame maxima and percentiles, missed deadlines, allocation capacities,
host buffers, copy bytes, collision rebuilds and deferred GPU memory. Require zero movement holds
under the stated walking/I/O conditions and no work proportional to the complete fine world.
Check an unpaged game for the same state and picture, no additional I/O or allocations, and no
measurable frame-cost increase. Whole-repository verification stays with CI.
