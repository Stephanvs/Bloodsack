# A sea horizon that arrives after the title

The [high-view follow-up](sea-horizon-followup.md) corrects the first mean's
lighting and arrival reset policy. This original startup experiment is retained.

Last light's final cold usable-title median is **2.985 s**, against **4.252 s**
for its matched control. One repaired visit still takes 3.361 s. The next
initial wait is the **near sea**, `liquid_sea_fs`: **1.536 s** outstanding in
the final diagnostic, requested at 1.039 s and complete at 2.575 s. This
checkpoint stops there.

## Compiler repair, then first horizon

WGSL already loops over the wave trains. Loop annotations produced identical
code; a height-only wave helper did not improve compilation. The winning
change routes the one or two selected shadow maps through one bounded call
site for each existing near/far filter. It retains `maps_for`, the filters,
their weights and arithmetic. Both pool and sea programs use it. A search
sample falls from 3.008 to 1.940 s even though WGSL grows slightly; this is a
call-structure result, not a smaller source string. The startup pairs below
confirm the repair separately from that isolated sample.

The horizon remains last after that repair, at 1.989 s in its diagnostic.
Live asynchronous hosts therefore put the near sea and a small mean horizon
in First, and the detailed horizon in Later. The mean fragment uses the
existing analytic infinite-plane silhouette, depth rejection and fog, with
the sea's material colour. It leaves the visible shore unchanged. Once the
real program arrives, it starts at that exact mean: the far water fades to
its full optics and the shore to its wet film over 300 ms of driver
presentation time. This first version reset picture state for another sea or
device; the follow-up preserves progress while sea settings change.
No new line or option is added to the authored game, and neither its saved
world nor game clock changes. Native and exact pictures use the full horizon.

All **36 existing native payloads are byte-identical**. The added mean entry
has two new native payloads. The shader bank now has 19 entries. The spare
fourth number of `SeaWaves.origin_level` carries the browser blend; no layout
grows. [Payload hashes](sea-browser-arrival/payloads.jsonl) and
[WGSL hashes](sea-browser-arrival/programs.jsonl) retain those facts.

## Three alternating pairs per version

Each experiment runs three alternating before/after rounds in one shared
`card.py 2` turn. Every mode/round gets a fresh muted hidden Edge profile,
then its warm HTTP-cache visit. System/driver caches remain intact. The game,
1280×720/native quality, ordinary player loop, 100 ms widget inspection and
actual Play clicks match the earlier 4.562 s experiment. No screenshots or
other work from this slice overlap the timing turn. All 24 clicks pass.

| Experiment | Cold title control → repair | Warm title control → repair |
| --- | ---: | ---: |
| Shadow-call compiler repair | 4.575 → 3.745 s | 1.014 → 0.935 s |
| Compiler repair plus gradual horizon | 4.252 → 2.985 s | 1.083 → 1.027 s |

The final repaired cold visits are 2.985, 2.917 and 3.361 s. Its cold first
complete-picture median is 2.884 s. Controls vary between experiments, so
the two savings must not be added. [startup.jsonl](sea-browser-arrival/startup.jsonl)
retains every sample and delivery hash; [compile.jsonl](sea-browser-arrival/compile.jsonl)
retains the isolated search, including clearly labelled diagnostic omissions
that are not shipped. The [final timeline](sea-browser-arrival/timeline.jsonl)
shows the mean horizon in the first complete picture. The earlier CPU ×4
simulation remains a [separate, pre-sea-repair trace](last-light-after-ground.md).

## Pictures and the handover boundary

Before/after pictures use identical camera and frame uniforms at frame 512,
zero elapsed game time and GPU/compositor completion. The rough fixture only
changes wind to 24 m/s and the camera in a temporary generated game copy;
[the two patches](sea-browser-arrival/rough-source.jsonl) leave authored source
untouched. Worlds differ only in documented UI/render frame counters.

| Full endpoint against original | Largest channel difference | Pixels beyond 6/255 |
| --- | ---: | ---: |
| Title view | 25/255 | 17 / 921,600 |
| Rough sea | 4/255 | 0 / 921,600 |

The compiler-only endpoints were 22/255 and 3/255 respectively. The unchanged
whole-picture threshold is one pixel in 1,000 beyond 6/255.
[pictures.jsonl](sea-browser-arrival/pictures.jsonl) retains both stages.

Real horizon completions are held while Title enters Play and ticks advance
0→5. Then zero-time player frames keep the world and clock fixed. The driver
clock alone selects 0/150/300 ms fade captures. There is no synchronous horizon
creation or GPU error. Switching to full at amount zero changes 1,660 pixels
beyond 6/255, versus 1,924 in an adjacent unchanged-mean control; rough sea is
5,134 versus 5,349. Neither exceeds ordinary frame variation. These views
cover the wet shore and nearby waves; they do not prove the distant boundary.
The follow-up supplies that missing coverage. The three fade pictures are
[0%](sea-browser-arrival/island-0.png), [50%](sea-browser-arrival/island-50.png),
[100%](sea-browser-arrival/island-100.png), with the corresponding
[rough 0%](sea-browser-arrival/rough-sea-0.png),
[50%](sea-browser-arrival/rough-sea-50.png), [100%](sea-browser-arrival/rough-sea-100.png).
The two `*-arrival.jsonl` files retain every frame and counter exclusion.

Reproduce with `tools/web/title-startup-pairs.mjs`,
`sea-compile-pictures.mjs` and `sea-arrival-prove.mjs`; their headers give
arguments. Timing source is `14dba98c` plus this repair; delivery hashes
identify the measured files.
The change is rebased onto `9684fa19`, including the joined physics/input
repairs. Whole root `blood check`, all 59 liquid tests,
`python docs/api.py --check` and the shader stamp check pass. The full suite
also guards the native late-sea path: it keeps its original two-program
admission and does not request the browser mean. Full cross-platform
verification remains pending CI.
