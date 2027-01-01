ISSUES

# Last light with the repaired engine

This follows the [original authoring trial](newcomer-3d.md). The original game
remains the witness. All work below uses a copy, with the complete rendering
stack: `light.Dynamic`, `air.Outdoors`, terrain, liquid, effects and pages. Both
lighting and atmosphere use the game's Low tier. Blood remains pinned to 0.0.27.
The runtime implementation is
`a4ad3c58350addc7b6c8e40ff0eb0749ef2f08067faf8fa8393e2f0abb016e78`,
on joined base `091c30eecf374ed256488d5bbb810184b4ea3380e0ab280234b13166eb35e7a2`.
It includes the joined terrain and reflection work. The native source copy,
measurement programs, raw results and full-resolution pictures are separate
handoff artifacts under `.scratch/last-light-joined-fire`. Browser GPU behavior
has not been validated by these native checks.

## The repaired authoring flow

The copy has no first-tick guard, manual liquid bootstrap or loop replacing the
library rain's floor forces. Pages hold the first fixed step themselves. A pool
is visible behind the paused title before liquid simulation starts. The game
uses one sampled `fx.rain_on` description for the highest of terrain, pond and
sea, keeping its root at the world origin.

Flat `fx.rain()` can follow a player in X and Z. Height, rotation and scale are
still refused. Sampled `rain_on` remains anchored: moving its root would move
the sampled hills. One cloud covers the supplied square while the player walks
under it. Supporting a moving sampled cloud needs world-coordinate sampling on
the card and was left out of this repair. Tests cover a walking player in both
cases, and the refusal when a sampled cloud itself is moved.

The earlier focused repair runs passed 143 page tests, 91 affected core
lifecycle/recording/snapshot tests, 35 liquid tests, 158 tool tests, 18 Harbour
tests and 16 replay tests. The complete game's twelve tests passed after removing
its workarounds. The latest effects run on the joined reflection base passed
all 76 tests. Those runs also passed both required copy proofs: the inspector and live-effect
tests, and the fresh 3D starter's checks, profiling, repeated screenshots and
physics-package diagnostics. The effects package's `sack check --quick`
passed, along with guide markers, generated API and diff checks.

First-command fetching and the first-build investigation are recorded in
[first-build](first-build.md). An earlier complete joined desktop entry, before
the lamp-body repair,
built in 28.68 seconds beside other work on a 16-core, 32-thread computer. Its
project store was new; the shared package cache, compiler installation and
operating system caches were retained. This is a historical observation, not
a build-time claim for the code reviewed here or an isolated speed comparison.
The 28.13-second build used for the replacement pictures builds the capture
entry, not the complete desktop game. The useful first-build bound and its
colder observations remain in that investigation.

The checks below concern the lamp-body repair on the final joined base.

## Review of the pictures

Four replacement 1280 by 720 overview pictures were rendered through the
full native renderer in a hidden GPU context, with no audio device. Each view
received sixty ordinary simulation/presentation frames before capture. The
pictures use the joined terrain/reflection base and the lamp-body repair. The
optimized policy's night PNG is byte-identical to this capture (SHA-256
`ac678f8edda50d23572d5d88c72b6f7408e6b9f592bc94a54949f49f7b3e9a2d`).
Every capture ended with empty renderer and world problem lists. These are
visual correctness checks, not frame-time measurements.

The four overview views begin at game times 0, 30, 95 and 170 seconds. Their
lighting hours are 14.0, 18.9, 19.8 and 20.8, respectively. Daylight is staged at
14.0 to inspect shadows; the actual game begins at 18.5. Weather and game
composition remain the game's own. The repaired copies have identical
`game/game.blood` bytes: SHA-256
`0f29bf52babb6c264b0c28677033fd6f07b7cf054c87476b226d95697a56d882`.
The capture entry sets phases and fuel; it does not change the game source.
Earlier title, close-pond, unlit-beacon and low sea views support the unchanged
pond and sea judgments below; they are not replacement night-light evidence.

### The night fire

The previous repair report wrongly called the missing orange wash an
improvement. The fire was not illuminating the sand: Last light draws an
ordinary opaque orange ball, 0.3 by 0.4 by 0.3 metres, exactly around its point
lamp. Dynamic shadows and path tracing both stopped the lamp inside it. Basic
lighting has no lamp shadows, which is why the earlier simple view was bright.
This was an authoring trap, not evidence that the campfire intensity was wrong.

The repaired engine recognizes a rigid opaque model that closes around a point
lamp and fits within 0.5 metres on every world axis, after rotation, scale and
stretch. Up to 4096 triangles, it checks 26 fixed directions and omits the body
only from that lamp's shadow maps and shadow rays. The sun and every other lamp
still see it. Open lantern posts, an open-bottom shade, bending models and
nearby glowing objects keep their shadows. Larger closed solids stay dark and
get a named problem with the source position, model and remedy. Models above
the triangle limit also retain shadows and report a remedy when their bounds
contain a lamp.

The 4096-triangle bound covers a 32-band sphere (3968 triangles). Browser
lighting retains eligible rigid opaque geometry while models arrive, only
when Dynamic or active path tracing asks for it. Basic retains none. The
native lazy path applies the same size and triangle limits. Each triangle
stores 36 bytes, so one mesh has at most 144 KiB of payload, plus container and
allocator overhead. Last light's actual core store contains a 12-triangle
box, a 2208-triangle ball and a two-triangle plane: 79,992 triangle bytes on
the retained path, or 79,488 for its native lazy ball. Its terrain and liquid
use their own layers. Per-instance source lists add scene-dependent memory;
these figures are not total renderer memory.

The local test origin and its cache key use the same grid, the longest model
side divided by 1024. A 200-pose carried-body regression keeps one answer with
zero allocations in the warmed policy. At most 1024 answers per mesh are kept,
replacing the oldest when full. Only source positions and kinds invalidate the
lamp lookup; flicker does not. Instances query an x-sorted lamp list and reject
by sphere distance before inverse transforms. The world's previous transforms
identify moved instances; there is no second copy of its instance words.

Two further regressions hold both lamp and transform words still while a file
arrives two pictures later and while a closed model is replaced by an open
one under the same name. Both pass with ordinary Sim and a nonblocking driver
that refuses buffer readback. A pending instance uses model 0; arrival and
replacement append a new renderer model number. The existing model-change
invalidation is sufficient, so these checks needed no runtime change.

The replacement dusk and night views now have a warm pool of firelight on the
sand and shadows from props around the beacon. The island outside remains
cool. Daylight shadows, the pond and rain remain present. No campfire strength,
reach, exposure, night setting or game code was changed to produce this repair.

### Numerical controls and CPU cost

The [native regression](../../../examples/lamp_body_check/README.md) runs 16
fixed HDR cases: box and terrain, Medium and High, path-traced controls, the
actual ember, a single four-post lantern, a nearby glowing caster and a large
closed box. It uses 5 by 5 ground patches one and ten metres from the source,
dividing out exposure, with 256 fixed path samples for the reference. All 16
joined cases passed. The retained original binary fails the same regression:
Medium's ember near/far ratio is 0.994 rather than the required two.

On terrain, the repaired Medium and High near values are both 6.77797, against
6.76093 for unobstructed path tracing, within 0.3%. Their near/far ratio is
about 107; the enclosed-ember path-traced ratio is about 106. The lantern still
casts a strong diagonal shadow, the nearby glowing ball still casts, and the
one-metre box remains dark and produces exactly one enclosure problem.
Removing the gather hook from the policy tests made three of six then-existing
body tests fail; the source was restored before the passing runs.

The paired CPU-only `World.gather` program used an optimized native build with
`gpu.Sim`, alternating enabled and disabled renderers after 120 warm pairs,
for thirty seconds per scene. It changes all point strengths every frame and
one actor's rotation in Last light; in the large case a tenth of instances
move. It brackets gathering only, excluding command submission and scene setup.

| Scene | Without rule | With rule | Extra |
| --- | ---: | ---: | ---: |
| Last light: 36 instances, two lamps | 0.01977 ms | 0.02023 ms | 0.00046 ms |
| 10,000 instances, 64 point lamps | 6.2885 ms | 6.6588 ms | 0.3703 ms |

Last light is below the 0.05 ms aim. The large case narrowly misses the 0.3 ms
aim; its median 64-pair batch overhead was 0.3274 ms, p95 1.0478 ms, on a shared
machine about 62–74% busy. This is processor work with the simulator, not a
native GPU-driver or browser timing. The 6.3 ms baseline includes instance
packing, view selection and simulator buffer writes; its distribution was not
profiled. Source and raw measurements accompany the artifacts.

Path tracing shares the 3D source-body records and policy. `light2` is unchanged:
its 2D field already permits 0.3 metres of source penetration and a 1.5-pixel
offset, allowing a source embedded in a small visible caster to shine. It has
no 3D triangle-closure test.

### Final handover checks

The final joined-base run passed 70 focused tests across render, light, rays
and paths, with no failures or compiler refusals. The later arrival/replacement
run passed all eleven body tests, including two new cases, for 72 distinct
focused tests in total. The six affected packages (render, light, rays, paths,
air and scenery) passed `sack check --quick`; generated shader stamps, API,
guide markers and diff checks passed too.

A newly built sack binary passed
`python tools/core/prove.py SACK inspector in_3d`: the inspector copy compiled
and its inspector/live-effect tests passed; the new 3D starter passed checks,
profiling, repeated byte-identical screenshots and physics-package diagnostics.
Both proofs exited successfully after 531.7 seconds within the 900-second owned
process limit. The subsequent loading regressions changed only tests and their
README; no runtime source changed after these gates. Full verification remains
pending CI.

### The small pond

The pond is present on the title. Its angular outline is still visible during
play, especially under the evening light. A close comparison keeps the pool's
0.25 metre cells and material unchanged and changes only the island's terrain
from 32 one-metre cells to 128 quarter-metre cells over the same extent. The
bank and its water intersection follow that change. The coarse terrain has
only a few triangles across this hollow.

This is insufficient authored terrain resolution for a small round bank. The
terrain shader already interpolates normals; smoothing the water normals
cannot round the intersecting ground triangles. Quietly changing the terrain's
geometry in the renderer would also separate it from collision. Finer terrain
sampling is a small game-side improvement, demonstrated in the copy, rather
than a reason to change liquid defaults. The simple shapes and plain materials
still give this scene a prototype appearance.

### The sea

The sea remains a flat plate. At low eye level its far edge is visible before
the actual sky horizon. The game explicitly draws a 140 metre wide, 0.1 metre
thick box for it; it has no liquid material, waves or water reflections.

The engine should offer an explicit open-water surface for this use. The
current liquid API describes closed rectangular pools with a finite solver,
not an ocean. Making a coloured box acquire water behavior would change
ordinary models. An ocean with a stable horizon, suitable surface detail and
clear limits is separate rendering work, not a small default correction. No
engine change for the sea is claimed in this repair.

The original witness and its earlier judgement remain unchanged. The new
pictures support the repaired title, water, rain and daylight shadows, and
separate the remaining sea feature gap from the game's coarse terrain. Full
repository verification remains pending CI.
