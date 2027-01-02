# Terrain and tiles larger than memory

Plan and implementation record, 2027-01-01. Initial source audit:
`31321a2c19656c3894f391d3b530431b3d785199f7373f7dbab52d3f09fec478`.
The file format, offline builders, source cache, drawing, local collision and the rough walking
proof are implemented. Later sections retain the estimates and intermediate results that led here.

## Rough landscape: completed player and car routes

Physics proof source: `0d61bb463f7135e0daa46f389a568f0224f4dfa5a5bcc8204ea08bf402341972`.
Native picture and timing source: `55411e92fd63cfd31c6b9741ced46418e1ec2e8336c704152a0afcd07ba9100f`.
Both use Blood 0.0.30. [The runner](../../examples/ground_check/LANDSCAPE.md) gives the build and
run commands. [The evidence](world-pages-rough/proof.json) contains every route report, the native
frame rows and each capture's game tick and actual solver position. The guide's `wide_land`
program includes a page function, player controls, follow, collision and drawing, with a window
entry and tests against absent and supplied fine bytes.

The immutable rough revision adds nine ridged octaves from 512 to 2 metres, branching cuts and
ledges on the mountain sides. A bounded baker regenerated 4,739 entries, of which 3,721 changed;
1,018 reused their existing immutable bytes. All metadata outside the revision remains identical.
The base index is preserved. The rough index's SHA-256 is
`e2aa910fcc618a1bab93ee00bafe57c691d38ee0ed4393f2b6841dd8035ee744`.
Four deterministic periodic materials supply colour, normal and height pictures without external
art. Height and slope choose grass, rock, scree and snow through noisy transitions.

Each CPU-only run traverses the actual winding valley from z=512 to z=15,872, with collision,
fine-source sampling, a real mover or a normal `phys3.Car` component. It does not impose actor
positions. The slow host delays replies by two seconds, serializes transfer at 8 MiB/s and reverses
simultaneous request batches. The same four outstanding terrain reads remain in use.

| Actor and file delivery | Travel, m | Startup held steps | Later held steps | Falls / missing fine samples | Replay / restored continuation |
|---|---:|---:|---:|---:|---|
| Player, 8 m/s, fast | 15,891.215 | 7 | 0 | 0 / 0 | exact / exact |
| Player, 8 m/s, slow | 15,891.215 | 248 | 0 | 0 / 0 | exact / exact |
| Car, 30 m/s, fast | 15,893.852 | 7 | 0 | 0 / 0 | exact / exact |
| Car, 30 m/s, slow | 15,893.852 | 248 | 0 | 0 / 0 | exact / exact |

`waiting_on_pages` reads the actual completed-step hold, rather than inferring it from a stopped
actor. Each run compares the complete Space bytes and world dump with its own recorded replay
and checkpoint continuation. Different delivery schedules may retain different caches; equality
across fast and slow complete worlds is not claimed. Slow delivery reordered 1,320 player replies
and 518 car replies. The early checkpoint is about 1.8 to 2.2 MiB. The proof releases the original
world before replay and loads one frame's recorded file bytes at a time; it keeps trace metadata,
not an archive of the hundreds of megabytes read along the route.

Before the priority repair, the slow car waited for nine steps together near x=8,634, z=2,421.
Optional ancestor reads occupied its four delayed request slots ahead of the next fine row.
`follow` now reads the direction from successive player places and, after root cover exists,
requests the next two fine rows before optional ancestors. It adds no author argument, saved
field, selected page, read slot or memory allowance. The full route then has no later hold.
Two isolated deliberate faults, removing the motion ranking and disabling the covered-view
comparison, each fail the intended regression. Existing idle selection remains allocation-free.

The peak source capacity accounting is **76,391,128 bytes (72.85 MiB)**. With the complete
conservative drawing and collision reservations, peak terrain admission is **386,344,904 bytes
(368.45 MiB)**, inside the existing 384 MiB limit. Peak queued host file bodies are 748,032 bytes,
already covered by source arrival reservations. This is terrain admission, not complete process
memory: render targets, material pictures, ordinary game state and the proof trace metadata have
their own costs. The CPU fixture reserves presentation room without opening a graphics device;
the native pictures use the real renderer.

### Native frame cost and pictures before material projection changes

The real hidden, silent Vulkan desktop host runs at 1280 by 720 with `air.Outdoors` at Low.
Three player and three car runs alternate **walk/car, car/walk, walk/car**, under one scheduled
card interval. Each warms for 300 pictures and measures the next 600 complete pictures. Nothing
is timed in game hooks. Continuous drawing-thread processor time gives the mean; frame cycles
calibrated against the same run give the estimated maximum and percentile. Waiting on the driver
or scheduler contributes no thread CPU time. The wall maximum includes pacing and those waits.
There is no periodic PNG readback or encoding during measurement, and the final picture and
shutdown are outside it. All six runs report zero on-demand program misses.

| Run | Mean thread CPU, ms | Estimated maximum CPU, ms | 99th percentile CPU, ms | Maximum complete wall frame, ms |
|---|---:|---:|---:|---:|
| Walk 1 | 1.224 | 6.606 | 5.439 | 23.553 |
| Walk 2 | 1.510 | 7.182 | 5.460 | 21.315 |
| Walk 3 | 1.484 | 7.655 | 6.967 | 23.625 |
| Car 1 | 2.135 | 8.762 | 7.982 | 23.289 |
| Car 2 | 1.927 | 9.222 | 8.430 | 23.485 |
| Car 3 | 2.891 | 14.033 | 10.767 | 26.384 |

These are complete native host costs, including source adoption, collision work and presentation,
not GPU ground-pass times. The worst measured frame exceeds a 60-Hz interval. Median run means
are 1.484 ms for walking and 2.135 ms for the car; no tighter peak promise is made.
[The chart](world-pages-rough/timings.svg) compares the complete runs in their measured order.

| Static view | Original textured picture |
|---|---|
| Winding valley | [valley](world-pages-rough/valley.png) |
| Steep ridge | [ridge](world-pages-rough/ridge.png) |
| High view within the finite landscape | [above](world-pages-rough/above.png) |
| Low sun | [sun](world-pages-rough/sun.png) |
| Same ridge with fine `(64,58)` absent | [missing](world-pages-rough/missing.png) |

Twelve consecutive full-size walking pictures span game seconds 3 through 14. They cross the
fine-page edge z=7,040 with actual solver motion. Two car pictures use seconds 3 and 9.

| Walk 1–4 | Walk 5–8 | Walk 9–12 |
|---|---|---|
| [1](world-pages-rough/walk-01.png) | [5](world-pages-rough/walk-05.png) | [9](world-pages-rough/walk-09.png) |
| [2](world-pages-rough/walk-02.png) | [6](world-pages-rough/walk-06.png) | [10](world-pages-rough/walk-10.png) |
| [3](world-pages-rough/walk-03.png) | [7](world-pages-rough/walk-07.png) | [11](world-pages-rough/walk-11.png) |
| [4](world-pages-rough/walk-04.png) | [8](world-pages-rough/walk-08.png) | [12](world-pages-rough/walk-12.png) |

Car: [first](world-pages-rough/car-01.png), [later](world-pages-rough/car-02.png).
PNG recompression preserves every scanline byte; no picture is scaled or cropped.
Inspection of all twelve stills found no open geometry seam or hole at the crossing. One-second
captures do not establish freedom from subframe shimmer or popping.

Collision and residency pass. Material projection remains an explicit visual limit: top-down
sampling smears the textures on steep walls, near detail is soft, and distant material variation
is weak. These are now a separate renderer follow-up, including ordinary terrain and the browser.
The rough source also raises the conservative distant-shadow error bound: the walking view names
95.34 texels and the high view settles near 84.34, both above the one-texel allowance. The bound is
not a measured raster difference. A reference image is still needed before saying whether that
shadow error is visible; these pictures make no rough-shadow quality guarantee.

Validation for this piece: phys3 **277/277**, sack **478/478**, worlds **102/102**, vocabulary
**3/3**, pure source **5/5**, bounded baker **1/1**, and the guide's **2/2** plus its native entry
compilation. The incremental file checksum regression fails with its guard deliberately removed.
Whole-repository verification remains pending in CI.

## Room for collision

The instance reservation now bounds the leaves of the actual quadtree. At each internal level,
at most `(2r + 2)^2` nodes meet the near circle, clipped to that level's complete grid. Dividing
one node replaces one leaf with four, so one root emits at most one plus three times the sum of
those internal-node bounds. This gives 6,856 records for the largest paged view, instead of the
earlier 15,552-record estimate. It changes no selected patch, source slot or shader input.

Counting the same CPU arrays, storage, three upload slots and three uniform lifetimes releases
69.6 MiB of conservative drawing reservation. The unchanged 384-slot source and its drawing
reservation now leave at least 64 MiB inside the default 384 MiB total. That is room to admit
collision, not yet a claim that the finished collision cache or walking proof fits. A test compares
the bound with the independent global planner over view phases, heights and every detail width;
halving the bound deliberately fails. Collision must still account for its complete retained
capacities, builder scratch, pinned pages and deferred releases before using that room.

A turn at one place also bounds the conservative culling union. Before the repair, the ordinary
1,024-cell test scene began at 24,576 submitted triangles and ended a complete turn at 109,568
for the same view. Submission was 4.46 times the current need. A cache now rebuilds
from the current view before its proposed union exceeds both twice the visible triangle count
and that count plus 1,024 triangles. Small turns retain their upload reuse. The full-turn test
checks every visible patch remains included, the triangle bound at every angle, and zero
allocation on the final unchanged view. Disabling the rebuild deliberately fails the test.
The ground package passes 45 tests and the silent two-backend native suite passes 16 after these
changes. No new processor-time claim is made for this memory and culling step.

`worlds.GroundDrawingMemory.of` now owns the pure presentation allowance, shared by source
admission and drawing rather than copied between them. The renderer keeps an independent test
of its actual CPU records, GPU buffers and three upload slots over four views and both busy and
available paths. Halving the declared batch room deliberately makes those real allocations
exceed it. The table, staging and atlas terms are also compared with the renderer's real layout.
No graphics-device state enters source selection or collision admission.

### Fine collision source contract

The source now implements `sack.PagedGround`: geometry and available room, atomic chunk pins,
and a fine chunk loan. A loan has its 32-cell interior and one-cell halo in fixed arrays, so it
allocates nothing and needs no neighbouring fine page. A root or other ancestor never answers
`Ready`; waiting, failed and outside data remain distinct. Pins precede optional visual rings,
and an impossible union of body pins and player centres keeps the previous selection.
Collision bytes count in drawing admission even when the presentation content stamp is unchanged.

The opaque source snapshot shape is version 4. Versions 2 and 3 are refused by name before their
different layouts are read; current pins restore with exact bounded capacity. The four source
tests pass, and deliberately allowing an ancestor or skipping the byte limit makes the intended
tests fail. The shared fixed-array loan passes its no-allocation layout test. Worlds has 99 passing
tests after the corrected old-shape case, and ground has 47.

For the existing 32-cell mesh builder, nine interior/edge and flat/rough/holed cases keep retained
mesh capacities plus 16 KiB below 480 KiB. All bytes ever allocated during each build, plus
64 bytes per allocation, stay below 7 MiB; this also bounds the builder's peak. A 121-chunk cache
and this builder allowance total 63.719 MiB before the remaining bookkeeping. Those were provisional
builder-only figures. The adapter now reserves 15 MiB: 7 MiB for one mesh build and 8 MiB for bounded
checkpoint scratch, plus 480 KiB per retained chunk and a conservative metadata allowance.
The prepared square shrinks to the available capacity; actual walking acceptance remains to be proved.

### Fine collision adapter

`w.phys.stand_on_pages(mut w.land, w.transform)` reserves fine chunk pins and collision bytes
before it grows its workspace. It builds at most two meshes per source per call. Stable mesh
slots and reusable actor, key and wish arrays prevent growth with the travelled distance.
Body bounds include the solver's maximum per-step travel, turning radius and authored moves.
Custom step durations pass the same seconds as the third argument.

A transient solver mask holds complete contact and joint groups without changing `Body.time`,
enabled state, velocity, spin, sleeping groups or joint memory. Existing contact manifolds are
copied exactly while other groups solve. Per-step forces do not accumulate through a wait.
Movers keep their stand-ins; car queries leave held cars alone. A first cold step has no omission
warning, and a later omitted follow or adapter call is named once with the line to write.

A component car keeps its last safe speed and wheel sample during a hold, including suspension,
steering, contact, slip and accumulated rotation. Controls remain editable; they take effect when
the fine chunks arrive. A two-car witness keeps one driving while the other waits for a new place,
then continues both exactly from a held snapshot in all four step entry points. An initially missing
source imports the car body without adding wheel force or turn. Removing the drive hold guard makes
the retained-wheel test fail.

The split step also remembers the actual authored pose read for each paged actor. A pending move
can differ from its safe physics pose without being a write between `begin_step` and `end_step`.
Only an intervening change is named, even when it rewrites an earlier pending target. This read
sample is transient, omitted from snapshots and costs nothing in a game without paged actors.

The optional warning for a source that has never been attached to physics is omitted: scenery
may share a world with unrelated bodies. Source, drawing and collision comments name the needed call.

Paged physics bytes retain canonical fine samples, global chunk keys and immutable stamps in
stable mesh slots, rather than expanded triangles, adjacency and BVHs. Restore rebuilds these
derived caches before the next step. Ordinary space bytes keep their existing format.
`sack.snapshot` checks only the ground's compact samples and slot markers against its 8 MiB scratch,
including copies. Ordinary bodies, contacts and authored meshes do not enter that ground allowance.
The source checks its own directory and resident bytes against unused source room plus idle checkpoint
scratch before copying them; raising the source limit can make a refused checkpoint fit.
These are whole checkpoints, not an incremental save of the complete explored source.

Known limit: transactional `World.reload` first clones the current world, including its expanded
ground meshes, before it reads the compact saved samples. The encoded checkpoint contains no expanded
meshes, but this short-lived old-world copy is additional memory during restore. Replay duplication
also retains its existing full-world copy semantics. A reload-specific copy seam remains future work.

Workspace preflight is independent for each source. A refused source retains only its known
footprint and existing safe state; another admitted source can continue collecting actors and
refreshing chunks. When no actor workspace fits, the solver checks moving bodies against refused
footprints directly, and movers make the same bounded check. This also covers bodies and movers
introduced after selection, or before a step whose adapter call was omitted. Bodies outside those
known footprints continue. Unknown source geometry still uses the conservative global cold hold.

Admission gives followed player centres and nearby moving bodies priority, then awake bodies and
sleepers by distance with stable ties. Unserved ranges wait individually. An oversized requirement
union cannot freeze served players. Sleeping bodies retain their sleeping groups through eviction
and become pushable normally when the player approaches. One updating problem gives the current
held count and latest missing chunk, rather than appending one problem per place.
Actor lookups use stable body indices and the owner's sparse entity index; only new bodies and
movers need a fallback map. Holds use union-find over solver contacts, sleeping groups, joints and
wheel contacts. New contact propagation runs through the solver's existing broad phase.
Unchanged actor ranges and ready selected chunks reuse their plan without sorting or per-chunk searches.

The focused adapter suite includes exact continued stepping after snapshot,
sleeping contact preservation, disabled and directly added bodies, a connected joint group,
late first data, delayed teleports, movers, custom seconds and raised replacement chunks.
The finished rough-landscape route and I/O results are recorded above.
The crowded-source test walks 2,160 steps among 300 distant sleeping crates: the player is never held,
reaches and pushes a 20-kg crate, while a distant crate stays asleep. A 2,000-body source saves more
than the former 768 KiB physics cap and continues byte for byte after restore. The paged-to-ordinary
stand_on refusal passes. Disabling the solver mask or writing expanded checkpoint meshes makes the
intended focused test fail; both deliberate faults were restored. Final package counts and repeated
CPU times are recorded with their measured source below; the completed walking proof is above.

### Collision processor cost and repair checks

Measured source: `8419655fc44747943ef9f9e6e9ac20391ae6b6676d9daa07dc32a4d0f782bec7`.
The CPU-only `ground_check.collision_time.main` fixture compares identical 128-cell flat geometry
and Body/Collider components. Every mesh is ready before bodies are added. It measures one continuous
calling-thread kernel-plus-user interval, divided by fixed steps, with other swarm work continuing.
Three paired rounds use ordinary/paged, paged/ordinary and ordinary/paged order. Sleeping runs settle
for 300 steps then measure 8,192; forced-awake runs warm 64 then measure 2,048 (8,192 for zero bodies).
The earlier short 256-step awake samples are retained as preliminary data, outside these summaries.

![Collision processor increments, with ranges](ground-collision-times.svg)

| State | Bodies | Median extra ms per step | Smallest | Largest |
|---|---:|---:|---:|---:|
| Sleeping | 0 | 0.002 | 0.000 | 0.004 |
| Sleeping | 200 | 0.046 | 0.040 | 0.050 |
| Sleeping | 2,000 | 0.374 | 0.355 | 0.414 |
| Forced awake | 0 | 0.000 | 0.000 | 0.004 |
| Forced awake | 200 | 0.023 | 0.023 | 0.046 |
| Forced awake | 2,000 | 0.847 | 0.435 | 1.648 |

Every run has zero warm heap allocations; contact counts and complete physics digests agree exactly
between ordinary and paged pairs. Sleeping 2,000-body steps meet the revised 0.5-ms ceiling and miss
the original 0.3-ms wish. The forced-awake median misses both, with substantial variation between
pairs. No stronger processor-time claim is made. The [raw samples and method](ground-collision-times.json)
include absolute costs, all paired increments and every preliminary short awake interval.

Final repaired packages pass: phys3 271/271, sack 464/464 and worlds 100/100. Those include the 300-crate
walking case, exact 2,000-body checkpoint continuation and one updating diagnostic. Reintroducing
the global crowd hold, the former whole-physics cap or accumulating wait diagnostics makes each
corresponding focused test fail; all three deliberate faults were restored. Edit-check passes 3/3.
Two added regressions cover independent source refresh and newly added direct/ECS bodies and movers
inside a refused footprint, while an outside body continues. The refusal-only follow-up is later
than the measured source above and has not been retimed. Both refusal-specific regressions fail
with the corresponding fault in an isolated source fixture; the root sources stay unchanged.
The inspector-copy proof and new-3D-game proof pass with the fresh development tool, as do the
three-package `sack check --quick`, whole-project compilation, API freshness and diff checks.
The quick check finds no clock or counter reachable from those packages. Full verification remains with CI.

## Follow-up to the read-only drawing piece

The source now has 384 slots and saved shape version 3. Older stream shapes are refused before their
different arrays are read. A direct directory-to-slot table replaces resident scans during sampling.
Unchanged presentation loans use a content stamp, including player keys, scale and tilt. Settled
uploads return before polling fences or writing the mapping table. Walking inside an unchanged
selection uploads only the player centres, eight bytes per player; active game-tick fades still
update the table. Cached abandoned CPU pages never keep upload work awake.

`follow` chooses distant caster requests from recorded directory errors and the given player places,
without a drawing-to-update channel or a saved environment in Ctx. A greedy quadtree refines the largest
error in far-map texels. Its sun-independent bound uses a minimum solar height of 15 degrees; tilted
terrain uses the full caster reach and a conservative displacement bound. Extra leaves reserve at
most one eighth of the same limit, charging each for source, retained CPU and GPU bytes. Visual pages
come first. When four distant players overflow the slots, shadow requests go first, then equal far
rings for every player; centre pages precede all rings. Complete rings are not promised for four
distant players at the defaults.

Drawing uses the finest pinned page actually uploaded for each 128-metre fine-page tile. Its raw
mesh stitches to the larger stride on each neighbouring tile. The selection, immutable content and
placement determine caster identity; fade ticks and pictures do not. Far depth is drawn only when
the existing map round clears its layer, so arrivals schedule the usual future refresh. A settled
receiver-error bound over one texel names actions. Selection still aims for 0.2 texel, while bounds
inside the map's filtered footprint need no permanent warning. This remains "as good as memory
allows", not a universal 0.2 texel promise.

Admission counts one GPU atlas lifetime. An old atlas, table and all three staging buffers remain
charged until the marker after its last submitted picture completes, including replacements with
larger or smaller worlds. Drawing names that temporary wait in `unfinished`, rather than treating
it as a permanent game problem. Ordinary and paged loans accumulate for the picture, retain their
own styles, and share one surface render pass. Both shadow passes keep the depth already drawn by
models and other ground.

### Landscape and native shadow proof

The formula-only source in [landscape.blood](../../examples/ground_source_check/landscape.blood)
contains all 21,845 immutable pages of a 16.384 km square, with real checksums and parents derived
from their children. The resumable baker publishes the index only when its manifest is complete.
[The runner](../../examples/ground_check/LANDSCAPE.md) uses the real desktop host at 1280 by 720,
hidden and silent. These full-size PNGs were recompressed without changing any RGB value.

| View | Picture |
|---|---|
| Winding valley | [valley](world-pages-pictures/valley.png) |
| Ridge over kilometres | [ridge](world-pages-pictures/ridge.png) |
| High overview, including plain and lake bed | [above](world-pages-pictures/above.png) |
| Low sun, selected casters | [selected](world-pages-pictures/sun-selected.png) |
| Same ridge with fine page `(64,58)` absent | [missing](world-pages-pictures/missing.png) |
| Low sun, root casters only | [root](world-pages-pictures/sun-root.png) |
| Low sun, ordinary finest-terrain casters | [truth](world-pages-pictures/sun-truth.png) |

The three low-sun pictures have the identical paged surface and near shadows. Only their distant
maps differ. The ordinary truth uses eight 2048-cell, one-metre tiles and refuses a far-map frustum
outside their region. Its extra oracle memory is outside the paged admission limit.
Against that truth, root casters differ at 1,823 pixels by over three RGB units, with maximum
channel difference 27 and mean 0.016599. Selected casters differ at 20 pixels by over three units,
with maximum 7 and mean 0.002524. Each image contains 921,600 pixels. The conservative low-sun
bound is 0.817273 texel; this is a geometric upper bound, not a measured raster difference.
It produces no permanent problem line under the one-texel filtered allowance.

A separate actual D16 readback test compares selected raw pages with ordinary finest terrain on
Direct3D12 and Vulkan. Each backend compares 516,533 occupied texels, with zero differing values.
It warms pages using 32 by 18 sunless pictures and captures maps at 128 by 72. Replacing the
selected raw slot with the root makes the test fail.

Inspection found no open geometry seams or holes in these static views, and the missing-page
view retained its parent. The source is intentionally smooth and these pictures do not establish
freedom from popping, shimmer or wrong normals on rough terrain. The overview's regular material
teeth and the visible outer plate remain explicit limits of this fixture. A rougher, textured
landscape and a twelve-picture crossing belong to the collision and walking proof.

### Drawing-thread processor time

The instance-submission follow-up shares view selections, batches patches by mesh size and merges
uniform raw caster regions. Its final continuous-clock result and full picture evidence are in
[ground results](ground-results.md#instance-submission-and-its-busy-ring-path).

Measured source: `988884fdec5e6e42adf1cbb5d0a1016ddaffde4c94de27ff146f6558a15072c9`.
Three balanced rounds compare an empty spatial host, ordinary 1,024-cell terrain and the paged
16.384 km landscape, still and walking at 8 m/s. Each hidden silent real-time run has 400 settling
pictures, 400 warm-up pictures and 240 samples at 1280 by 720. A continuous drawing-thread
kernel-plus-user interval supplies the mean; individual peaks are calibrated cycle estimates.
No on-demand pipeline miss occurs. Every walk crosses 8,320 metres, from 8,310 to 8,341.866.

The largest paired mean increments are 0.261 ms ordinary and 0.456 ms paged when still, and
0.586 ms ordinary and 0.651 ms paged when walking. The conservative slowest-picture increment
is 2.861 ms for paged terrain against the matching empty mean, above the two-ms wish. Empty
hosts also have large individual peaks; their maxima are retained separately. The accepted
improvement does not claim that the strict peak target is met. [Per-run measurements](ground-drawing-times.json)
retain the method, full source SHA, absolute costs and paired increments.

The loading gate now asks the provided layers' spatial inventory before it chooses the opening
path, so terrain without ordinary models prepares both storage and uniform families behind
loading. A real hidden native-host regression checks this with forced-busy instance slots, and
refuses any on-demand gap after the first completed game picture. A flat game retains its
existing opening path.

The earlier measurements below describe the previous implementation at their named commits.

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

## Read-only drawing

Proof code: `46f32e2a843cbd5c0973fa2a1342e0d3d9ac77602d61d74a834257de4e4a43ac`, on
`98b6d2004bfbb9227afa4aa8a2437e50a59853273288b86214dbc70f72c1793a`. The focused CPU run has
46 passing cases; the post-rebase preparation/editor run has 11, partly overlapping, and the
native proof has four. The required quick `sack check` passes all five terrain targets.
[Machine-readable results and picture hashes](research/ground-pages/results.json) record the method.

`ground.show(w.land, w.transform)` accepts `Store<worlds.GroundStream>` under the same `ground.Show`.
The store follows world-space players with `w.land.follow(mut cx, w.transform, [player_place])`.
Missing or invalid transforms are named before I/O. Single-component/custom-host calls use local
places. The source inspector remains opaque, now saved shape version 2.

One quadtree covers the global fine grid. Global parity, morph ranges, diagonal interpolation and
one height under the viewer are shared with ordinary terrain. A missing page changes only its
area's supplier. Healthy fine data remains exact near players. Encoded halos lend known heights
and painted coverage into a missing neighbour, over a 16-cell band at each level. Arrivals fade
for 30 game ticks. GPU publication starts its own fade at the current game tick, so an upload
queue cannot skip the transition. A pause cannot advance it; exact pictures finish it immediately.
Normals come from differences of this one global height field, regardless of patch supplier.

The planner refuses a nonfinite `Detail.near`, or one larger than eight patch widths, before
allocating a mesh. With at most twelve levels this bounds each planning vector below 32,768
entries. Six MiB covers its temporary vectors, including their allocator capacities. Ordinary
terrain's detail choices and planner are unchanged. Drawing reports its refusal in frame problems.

Each source retains one incremental CPU copy and one packed GPU atlas. No full finest raster is
constructed. One complete 187,008-byte page is copied per picture, then its mapping is published
in the same ordered copy pass. Three retained staging buffers have asynchronous completion
markers; an occupied ring keeps the last complete mapping rather than adding memory. Replacing
an atlas waits asynchronously for its last picture. A smaller replacement also charges the old
larger atlas until it retires. Device changes drop old handles and rebuild through the same pace.

For the 16.384 km directory the conservative source-plus-drawing admission is **234,949,576 bytes
(224.07 MiB)**. This includes source capacities and outstanding replies, the retained CPU copy,
two 53,858,304-byte atlas lifetimes, two 177,064-byte CPU/GPU tables, three 364,456-byte staging
allocations, decode/index scratch, fixed bookkeeping and the six MiB planner reservation. Only
one atlas is ordinarily live; the second lifetime is reserved for replacement. No collision
memory is claimed here. Material images and the renderer's ordinary frame targets keep their
existing separate budgets. A too-small source limit is named before retaining the drawing copy.

The focused numeric shader proof reads 64 boundary queries per state on Direct3D 12 and Vulkan:
healthy seams, a permanently failed fine page, delayed walking before/at/halfway/after arrival,
and cold parent/fine stages. Height error is at most **2.3841858e-7 metres** and normal-vector
error **1.8980711e-7**. Paint coverage and hole counts are checked too. Another actual surface
proof opens a hole across four pages and reads painted pixels on both sides of a page border.
The rendered near/far depth oracle compares **188,802 visible pixels per backend**, with **zero**
pixels over 1e-5 and maximum depth difference **1.1641532e-10** against one whole terrain.

Nine deliberate faults are caught: advancing arrival fades immediately, wrong global vertex
parity, skipping upload-time fade age, omitting full lifetime admission, removing the spatial
height blend, ignoring holes at the actual vertex entry, skipping paint fades on CPU or GPU,
and accepting an unbounded detail radius. Every fault is restored before the acceptance run.

These are correctness checks, not frame-time or walking-deadline measurements. An unpaged game
keeps the existing five-program preparation inventory, buffers and passes. Its existing native
shader payloads are byte-identical. All ten ground WGSL modules, including the numeric oracle,
validate at WebGPU default limits; the compute layout is created too. This is native module/layout
validation, not a browser run. Full repository CI, browser drawing and recovery remain pending.

Near and far, with complete data and with one permanently absent fine page:

| View | Complete | Missing one fine page |
|---|---|---|
| Near | [picture](research/ground-pages/near.png) | [picture](research/ground-pages/near-missing.png) |
| Far | [picture](research/ground-pages/far.png) | [picture](research/ground-pages/far-missing.png) |

### Parent normals and distant sun maps

The deliberately severe test uses fine ripples at four- and eight-metre wavelengths. The
[normal comparison](research/ground-pages/normals.png) shows complete fine data on the left,
then the drawing field with one fine page absent and its level-one parent on the right, one pixel
per metre. Across its
16,384 pixel centres, **16,366** change by more than one degree; mean change is **28.381666 degrees**,
maximum **111.8103 degrees**. The geometry loses the same fine ripples there. The shared field
keeps borders consistent; it cannot retain detail that the missing page would have supplied.
No stored normals or page-format growth is proposed by this result.

Distant maps draw the immutable root parent as sixteen global patches. Its caster identity uses
source content and placement, independent of fine residency or fade age. A root that is not yet
uploaded contributes no caster until it is ready. This provides bounded distant casters, **not
a general accurate distant-shadow guarantee**. The renderer names a root's nonzero geometric
error in ordinary frame problems and says that accurate distant shadows still need ordinary terrain.

The ripple fixture's measured fine-to-root height error is **16.485615 metres** over all 513 by
513 vertices. The fixture stores a deliberately loose 128-metre error bound; the number here
is the observed height difference. At sun direction (-4,-1,0), projection onto a horizontal receiver gives a conservative
horizontal displacement bound of **65.94246 metres**, or **270.1003 / 84.40635 texels** in the
500/1,600-metre, 2,048-texel far maps. This is a measured height error converted to a projection
bound, not an observed per-pixel shadow-displacement measurement. It is far above the existing
0.2-texel geometry allowance. Root hole summaries also use a majority rule, so fine holes can be lost even when height error
is zero. Error-selected distant page requests and pins remain unfinished.

Physics in the next piece must use **fine pages only**. During a visual fallback a body could
stand on a fine ridge while the drawn parent lies below it, or be held above missing fine ground
while a coarse parent is visible. Drawing residency and upload completion must never advance a
physics step. No collision, contact-hold, zero-hold walking or writable-page claim is made here.

## What exists

| Part | Already works in pieces | Still held or done as a whole |
|---|---|---|
| [Entity streaming](../../engine/worlds/stream.blood) | Cells wake and sleep under an entity budget; ids and changed components survive; an optional 64-bit origin moves by cells | The complete baked level, placements, ids and cell list; sleeping components stay in another world in RAM. Each stream step considers every cell |
| [Terrain](../../engine/worlds/terrain.blood) | Changes, bounds and content stamps per 32-cell tile; holes, four painted weights, rays and saves | All heights, holes, paint and optional mixes. `Terrain.new` accepts at most 8,192 cells per side. Saving serializes the whole terrain |
| [Ground drawing](../../engine/ground/ground.blood) | Global quadtree patches, local fallback, bounded paged uploads, culling and morphs; ordinary edits retain changed-row uploads | Ordinary terrain keeps its full copies. Paged capacities are bounded above; accurate distant parent shadows remain unfinished |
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
payload is 186,944 bytes; a 64-byte header makes a **187,008-byte file**. Drawing now reads these
same packed bytes directly, rather than the separate 223,688-byte packed buffer first proposed.

Source data, its retained CPU copy and the GPU atlas total **561,024 bytes per live page**.
The 266-page set takes 149,232,384 bytes; 288 slots take 161,574,912 bytes. Complete admission also
reserves another atlas lifetime, metadata, source replies, fenced staging, index/decode scratch
and bounded planning, as costed in the implemented drawing section above. Further requests wait
for room. Collision and any future extra shadow/body pins must compete under the same limit.

The original planning envelope for later collision and writable work was the following. Its
source/drawing estimates are superseded by the complete 224.07 MiB read-only admission above;
the remaining rows are still estimates, not measured allocations:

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
The three calls are:

```blood
// update: file work also goes on behind the loading page.
w.land.follow(mut cx, w.transform, [player_place])
// fixed_update, after authored moves and before the existing phys3.step call:
w.phys.stand_on_pages(mut w.land, w.transform)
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

### Writable ground: implementation plan

Part A is implemented: [atomic edit proof, limits and costs](research/ground-edits.md).
The implementation uses a 64-stroke FIFO, bounded ready batches and incremental rectangles;
the initial single-stroke estimates below are retained as planning history. B adds
[durable desktop overlays](research/ground-saving.md); C remains the browser persistence delivery.

Plan, 2027-01-02, from `fb346d0a90f71310eb27a399de020006b498101bf5ed6f0a90f61ced67bc8b2d`.
The three deliveries are A, atomic edits in memory; B, durable desktop overlays; C, the same
transactions in IndexedDB. This is a plan, not an implemented or measured guarantee.

The four ordinary terrain calls keep their names and brush arguments on `GroundStream`:

```blood
let stroke = source.edit(x, z, radius, worlds.Brush.Raise(-2.0), 0.5)
let hole = source.dig_hole(x, z, radius)
let paint = source.paint(x, z, radius, .Some(2), 0.5)
let mix = source.paint_weights(x, z, radius, math.Vec4.new(0.2, 0.8, 0.0, 0.0))
let status = source.edit_status(stroke)
// fixed_update: ask for strokes before these existing calls.
w.phys.stand_on_pages(mut w.land, w.transform)
phys3.step(mut w.phys, mut w.transform, mut cx)
// A game without physics calls this in fixed_update instead of stand_on_pages:
w.land.finish_edits(mut cx)
```

Every call only queues a stroke, even when its pages are resident. Thus a height read directly
after `edit` still returns the old height. `stand_on_pages` first commits ready edits, then reads
the new ground and updates collision and riders before stepping. `finish_edits` supplies that
fixed-step boundary without physics. A call from `update` stays queued until that boundary;
status polling never applies it. Waiting strokes with no commit call eventually name the missing
line. No world-derive hook, frame-clock check or new line is needed in a normal physics game.

Use a sixteen-entry FIFO and one active stroke. No later stroke overtakes its head, including a
disjoint stroke; this deliberately keeps replay ordering simple. A full queue returns a named
refusal. Each admitted stroke has one opaque saved token. Retain a bounded completion window;
queries older than it say their result expired instead of claiming success. Invalid coordinates,
nonfinite brushes, unsupported values, stale tokens and insufficient room are named.

Before changing samples, reserve the entire fine footprint, its canonical shared heights, halos,
and the child and parent pages needed through the root. Reuse the checked parent reducer. Generate
new immutable page versions against the old stroke input, so Smooth never reads its own writes.
Stage all resulting payloads and validate bounds and memory before publishing any of them. A
pending read, validation failure or refused reservation leaves the whole old terrain intact.
Geometry and paint revisions are separate: paint changes no collision stamp. Commit updates the
source field, parent bounds/errors, affected collision chunks, riders, drawing/history and shadow
identities as one stroke. GPU staging must publish a whole revision group, never half a border.

Resident payloads retain the existing 384-slot ceiling. Queue/results, planning keys, staged
versions, parent-builder copies, pending host bodies, old GPU versions and checkpoint scratch all
count under the source's configured limit; a brush too large for those reservations is refused.
Allocate edit state only on the first real stroke. A has no backing store, so dirty pages cannot
be evicted: exhausted room is a named refusal, never a reload of the unedited asset. B writes dirty
versions before eviction and keeps only bounded resident payloads; directory metadata stays
bounded by the source's existing maximum node count. A game that never digs allocates no edit
queue, copies or persistence worker, sends no new requests, and retains its unchanged fast paths.

Snapshots include queued strokes, tokens, generations and accepted page versions in A. In B/C
they identify immutable committed overlay roots and retain bounded resident simulation state.
Later disk edits cannot overwrite an old checkpoint's root. B writes immutable versions, then
one atomic commit record per stroke under the save root. C uses one IndexedDB transaction with
named quota failures. Acknowledging an older write never cleans a newer version; crash injection
must recover the whole old or whole new stroke. Ordinary key/value saves are not the page store.

Prove A against monolithic Terrain over interiors, edges and four-page corners: exact heights,
holes/paint, halos, normals, derived parents, collision/riders, pictures and shadows. Include
waiting/reordered replies, repeated polls, FIFO/full-queue cases, refused growth, paint without
collision rebuilds, and an update-requested stroke snapshotted before its next fixed tick.
Inject faults that split a stroke, reuse stale content or omit a parent/halo. Measure repeated
before/after idle costs and peak accepted-edit work; B/C add failures at each write stage and
old-root reopen/restore tests. Keep the existing distant-shadow limitations explicit.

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

## Square tile streams: next deliveries

Plan, 2027-01-02. Deliver reading/drawing, collision, then editing/saving separately. The existing
`TileMap` and its public names stay. `TileStream` uses the same `TileSet`, layer properties, cell
flips/turns, animation, sorting, parallax and standing-tile light behaviour.

The proposed author calls follow the ordinary map:

```blood
let map = worlds.TileStream.open("mine.tile-index")
// Or TileStream.open_saved("mine.tile-index", "slot-1").
map.follow(mut cx, how) // update, after setting the cameras
let stroke = map.set(0, 5, -2, worlds.Cell.of(rock))
let area = map.fill(0, 8, -4, 12, -1, worlds.Cell.of(rock))
let fitted = map.paint(0, 6, -2, ground)
map.draw(mut cx, how)
```

A stream lives in its own resource or an author-owned `Store<TileStream>`. `worlds.Part.tile_map`
continues to hold ordinary maps. The collision delivery extends the existing generic
`stand_on_tiles` adapter, before `phys2.step`, for the author-owned stream store.
Without physics, `map.finish_edits(mut cx)` commits ready edits. Stream edits return ordinary scalar tickets that an author may ignore in a plain statement;
queries distinguish `Ready(Cell)`, `Waiting`, `Outside` and `Failed`.

**The maker.** Deliver `sack tiles` with the reader, following `sack terrain`: either a named
`.level` TilePlan plus its pure set function, or a pure `TileMaker` definition whose function
receives one global 32-cell chunk key at a time. Build bounded page neighbourhoods and validate
neighbour halos before publishing the new index; keep old immutable files. The guide starts
from an empty project and ends with a walking camera over more cells than memory can hold.

**Reading and drawing.** Keep 32x32-cell chunks. Bundle 4x4 chunks in each 128-cell layer-page:
130x130 packed u32 cells including a one-cell halo, 67,600 payload bytes plus a bounded header.
Reuse `Files` page requests and the existing 187,008-byte host reservation. One bounded index
holds square cell size, finite signed cell bounds, shared set/layer metadata and sorted present
page identities. Initially cap it at 16 layers and 21,845 total present pages; encoded index bytes
and decoded set metadata have their own caps, which can admit fewer entries. Missing indexed
entries inside the bounds mean known empty; unread present pages mean Waiting. Name unsupported
grids, bad cells and incompatible indices. No whole-world cell scan or allocation.

Own a bounded resident `TileMap`; move chunks in/out, release their cells and repair layer indices.
Reuse its drawing and lighting. `follow` reads the whole/split cameras from `Ctx` in one call.
Call follow after cameras in update or late_update, and draw with Ctx so missing or early
follow produces a visible, actionable problem. Union every camera's requirements with each layer's offset/parallax
and the existing standing-tile caster margin. Adopt replies in fixed order with fixed work counts.
The collision delivery uses the same adapter; see the collision contract below.

**Collision.** Implement the existing `sack.TileGround` and extend `engine/phys2/tiles.blood` at its
stream-admission comment. Reuse its ghost-aware edges and chunk/rim marks; interior edits do not
rebuild neighbours. Supply `tile_info`, `pin_tiles` and fixed-boundary `commit_tiles`. Pin every
enabled body's swept/contact/joint group, including sleepers and bodies added directly to Space.
Waiting data holds the whole affected group before solving, preserving its old collision, poses,
velocity and joints. Resume without accumulated impulses. Name missing follow, wrong layers or
transforms, failures and refused reservations. There is one tile collision adapter.

**Budgets.** Default source allowance: 64 MiB. Use conservative fixed cross-host charges verified against actual retained cell/halo/index capacities,
replies, host buffers, collision reservations, queued/staged versions and checkpoint scratch.
Bound resident chunks/pages, requests, dirty keys and metadata explicitly. Refuse admission before
allocation if the complete required union cannot fit; never evict a pinned or unacknowledged page.
Shared atlas images, game bodies and frame targets retain their existing separate costs. Ordinary
`TileMap` allocates no stream state, sends no I/O and keeps its current paths.

**Editing and saving.** Keep `set/fill/paint/erase/fit` arguments familiar. Bounded FIFO tickets
reserve every touched page and auto-tile/outline halo, stage against old input and publish one
whole fixed-step group. Drawing, collision and lighting see that group together. Outlines stay
bounded by requested chunks; unknown pages never mean empty. Reuse desktop/IndexedDB
`OverlayJob`/root transactions, with canonical owned tile cores and reconstructed halos.
Use the existing saved/status/flush/problem, copy/delete/hold, stale-ack, old-root, quota and
replay/restore semantics. Unsaved sources keep edits in memory and refuse before losing their last copy.

Each delivery compares a small streamed map with ordinary `TileMap`: negative coordinates,
borders/corners, flips, auto-tiles, parallax, two viewers, outlines and light casters. A fake drive
generates only requested data from a logical world larger than the cache; delayed/reordered,
failed/oversized/stale replies and long walks/reversals must preserve bounds. Collision adds loose
bodies, lamps, a rolling body at chain ends and a joint spanning a late page. Saving repeats atomic
interruption, old-checkpoint and replay proofs on both hosts. Check an existing tile game for equal
state/picture, I/O, allocations and repeated cost. Navigation attachment, distant routes and automatic
persistence of arbitrary game entities remain later work.

## Navigation later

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
