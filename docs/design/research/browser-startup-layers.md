# Browser startup: the page, the picture and unused programs

Measured on 2027-01-02, at 1280 x 720/native scene quality in isolated muted
Edge on the RTX 3090. All timing uses the shared card lock; system and driver
caches stay intact. The [Last light report](last-light-browser.md) retains the
original three-pair headline numbers and functional proof. The diagnostic
timeline below adds explicit widget inspection and process CPU sampling, so
its one cold/warm pair is not a replacement headline benchmark.
The [interactive timeline](last-light-browser/startup-timeline.html) shows the
overlapping groups and both fresh-starter close protocols.

## What the player sees

| Moment | Cold diagnostic | Warm diagnostic |
|---|---:|---:|
| HTML first contentful paint | 0.680 s | 0.188 s |
| Canvas loading page | 1.158 s | 0.755 s |
| First complete 3D picture, still behind loading | 9.306 s | 12.053 s |
| Usable title with Play | 17.221 s | 21.192 s |

The initial HTML says “Loading game…”; the canvas then shows the engine's
loading page. The title is unavailable during most of this wait. Its screen
program itself is ready at 1.307 s cold and 0.868 s warm. The page waits for
Later graphics because named built-in shapes are treated like imported
models. That is a readiness-policy fault, not a requirement of the menu.

WASM download over localhost takes 40 ms cold and 13.7 ms from the warm HTTP
cache. `WebAssembly.instantiate` takes 12.3/9.9 ms, and `sack_web_open`, including
the game's start, takes 70.9/25.2 ms. Module-creation calls total 14.0/10.9 ms;
GPU-import create calls total 580/562 ms. Deferred browser compilation dominates
the long interval. New GPU devices reconstruct their modules and pipelines;
the warm HTTP/wasm cache does not remove this material-program work.

## The actual program groups

Times are request-to-completion intervals of asynchronous pipeline promises,
including scheduling and overlap, not CPU sums or GPU draw costs.

| Group | Cold interval | Warm interval | First actual use, cold / warm |
|---|---|---|---|
| Opening / First work, 49 requests | 0.889–9.096 s | 0.445–11.869 s | 3D at 9.306 / 12.053 s |
| Ground materials within First | 1.167–9.096 s | 0.593–11.869 s | In the first 3D picture |
| Sea and pools within First | 1.170–3.813 s | 0.595–3.914 s | In the first 3D picture |
| Air, 20 requests | 9.277–13.722 s | 12.038–17.062 s | 13.805 / 17.168 s |
| Scenery, 36 Vfx requests | 9.277–14.430 s | 12.039–17.679 s | 14.655 / 17.948 s |
| Active Dynamic family, 21 requests | 14.662–17.017 s | 17.958–21.041 s | 17.115 / 21.164 s |

Four Later requests start just before the first 3D submission, bringing the
number requested by that moment to 53. The initial group contains both ordinary and
inline terrain variants, including plain, layered and top-only material
programs. The two full `ground_layer_fs` pipelines finish about eight seconds
after request in the cold visit and eleven in this warm visit. The top-only
variants finish earlier, but First waits for both. Sea is currently First too;
the trace does not assume that it already comes later.

The [published trace](last-light-browser/startup-timeline-before.json) retains
all program/module events and browser process CPU samples. Repeated picture
entry sets keep their first occurrence; repeated GPU import-create calls are
summed by second. The tool can reproduce the full raw trace.

## Work after the picture is there

The cold run makes 236 pipeline requests. Of the 183 requests after the first
3D picture, 88 belong to the full scene arriving afterwards. At full
Dynamic/title readiness the count is 141. The remaining **95 dormant
catalogue requests** are 53 render variants, 24 light variants, nine lens
variants, seven shared render/Vfx variants and two shared depth variants.
The last program finishes at 131.229 s, about 122 s after the first 3D picture.

Between process-counter samples at 9.134 and 135.246 s, the isolated browser
uses 96.24 CPU seconds in its GPU process, 29.74 in the page renderer and 1.88
in its browser process. These counters include normal drawing and diagnostic
observation as well as compilation; they are not a pure compiler CPU counter.
They still show the processor work that continues while a title is already
usable. CPU time can exceed elapsed time because compilation uses workers.

## Repair one: built-in shapes do not hold the title for Later

`Display.arriving` now uses First readiness for built-in shapes. Actual custom
models retain their required preparation gate. Named images/files still
contribute their ordinary arrival counts. The simulated-device regression
holds a Later program pending, proves that a named built-in is whole, then
checks the custom-model control and its completion. It passes.

Last light's [after trace](last-light-browser/startup-title-after.json) shows
the title following the first 3D picture by 47 ms cold and 79 ms warm, instead
of waiting another 7.9/9.1 s for Later. The terrain compilation remains: this
repair does not claim that Last light now starts within three seconds.
The two diagnostic runs have different wall-time conditions; their absolute
latencies are not a controlled speedup comparison.

A fresh project was made with `sack new NAME --3d`. Its authored source and
manifest stay unchanged. It was built once with the old readiness conditional
and once with the repair. Three alternating before/after rounds each use a
fresh profile followed by a warm HTTP-cache visit. Every visible Play button
is physically clicked and must enter the game. The completed-cache control
lets current pending requests finish **after recording the headline times**
and before closing each visit.

| Fresh starter median | Before cold | After cold | Before warm | After warm |
|---|---:|---:|---:|---:|
| Loading canvas | 1.252 s | 1.375 s | 0.271 s | 0.335 s |
| First 3D picture | 2.436 s | 2.567 s | 0.363 s | 0.393 s |
| Usable Play title | 3.420 s | 2.693 s | 0.513 s | 0.460 s |
| Physical click accepted | 3.532 s | 2.807 s | 0.629 s | 0.566 s |

The separate immediate-close protocol exposes unfinished work across a reload:
its cold title improves 4.149→2.968 s, but the warm first picture regresses
0.499→1.154 s and title 0.701→1.222 s. In the completed-cache control the early
cold title still has a median four requests pending at click time and takes
another 647 ms to finish them before close. Before the repair it has none.
Finishing those requests removes most of the warm regression. Immediate
reload remains a real limitation; no claim is made that closing a device
cancels browser compiler work.

Both [immediate-close](last-light-browser/title-starter-immediate-pairs.json)
and [completed-cache](last-light-browser/title-starter-settled-pairs.json)
datasets retain all twelve visits and delivery hashes. No old starter or
Scenery numbers are used as controls. The implementation plan now names the
dated fresh-starter measurements.
The [source record](last-light-browser/title-starter-source.json) checks the
unchanged authored files and the one engine-source difference between builds.

## Repair 2: selected programs and imported titles

The browser now prepares First, then exact demands from live pictures, then the selected Later inventory. There is no idle Last queue. Imported files wait for their own geometry families and files, without an all-Later title gate. Loaded glass and faded geometry join First. Absent cards, bands, puffs, flat filters and sprite paints stay Last; their drawing sites request the relevant family if it first appears during play. A known scene without supplied or dense surfaces also leaves their shared lighting program Last.

Film holds its previous ready feature and AA choices while the changed choice's selected programs arrive. At most two new requests are pending in that family. The scale and jitter match the AA mode actually being drawn. Numerical look changes and accessibility choices that disable effects apply immediately. A ready choice switches with fresh history; native and exact pictures keep the immediate path.

The [new diagnostic](last-light-browser/startup-selected.json) requests **129 programs cold and warm**, versus 236 before: 95 dormant catalogue requests and 12 unused card/puff and flat blend/paint requests are removed. Last light supplies ground surfaces, so its shared surface-lighting program remains selected. No request begins after the full selected scene is ready. The cold final completion moves from 131.229 s to 18.055 s. The current trace's first 3D picture is 9.625 s cold / 6.537 s warm, its title 10.028 / 6.618 s, and Dynamic appears at 18.157 / 13.982 s. These remain one diagnostic pair, with explicit inspection, rather than a new headline benchmark.

The joined effects implementation now prepares an idle declared bank behind the paused title without advancing or drawing particles. The tool records the bank's completed pipeline requests separately from a visible particle pass. The bank finishes at 15.466 / 11.529 s; an absent active-particle marker is not a preparation timeout.

In the cold observation window nearest first 3D through final quiescence (9.571–22.237 s), Edge's GPU process uses 49.98 CPU seconds, its renderer 4.74 and browser 0.58. The old 9.134–135.246 s window used 96.24, 29.74 and 1.88 respectively. Both windows include drawing and observation, have different lengths and are not pure compiler-CPU measurements. All timing uses the shared card lock; system and driver caches remain intact.

The [imported-model proof](last-light-browser/selected-programs-proof.json) uses original solid, cut-out, mirrored, skinned and glass model files with an ordinary Play title. It requests 53 programs by that title and 82 after six actual N-key changes: full film plus Filter, MSAA, Temporal, low reflections, effects off, then the already cached full-film/Filter choice. Disabled Lens programs are absent before selection. Real asynchronous completions are held during the three choices that need new programs; at least twelve complete game presentations and world updates continue in each hold, with no loading frame, problem or GPU diagnostic. The full selected passes appear only after release. The functional title is 2.865 s in that instrumented visit; it is not compared with the starter's timing.

Focused native simulator regressions also cover First-only built-in/imported glass frames, no synchronous misses, First versus demanded-Later priority, one hundred idle scheduler turns without dormant work, late flat Multiply and Flash arrival, changed Film/AA choices, retry clocks, and the scene-reflection adapter. Full repository verification remains pending CI.

### Immediate-close starter, repeated after repair 2

The same four authored files match the original fresh starter byte for byte; the [source record](last-light-browser/selected-source.json) retains their hashes and the final deliveries. The [final pair data](last-light-browser/title-starter-selected-pairs.json) retains all twelve visits: three alternating before/after rounds, each cold then same-profile warm, closing immediately after a physical Play click is accepted.

| Immediate-close median | Before cold | After cold | Before warm | After warm |
|---|---:|---:|---:|---:|
| Loading canvas | 1.141 s | 1.224 s | 0.306 s | 0.340 s |
| First 3D picture | 2.274 s | 2.292 s | 0.360 s | 0.377 s |
| Usable Play title | 3.173 s | 2.411 s | 0.475 s | 0.468 s |
| Physical click accepted | 3.272 s | 2.519 s | 0.566 s | 0.570 s |

Every visit now has zero pending pipeline requests at the click, including cold visits. The earlier repair-1 warm regression is absent in this three-pair repeat; the individual visits and their variation remain in the data. This does not claim that closing a device cancels browser compiler work.

An [intermediate dataset](last-light-browser/title-starter-selected-one-pending.json) is retained too: with one unused surface-lighting request still pending on every cold close, warm title readiness was 0.840 s after versus 0.450 s before. Excluding that family from known scenes without supplied surfaces gives the final zero-pending result above. Dense and supplied surfaces still prepare their lighting First.

[The interactive comparison](last-light-browser/startup-selected.html) shows the request counts and the final paired startup distributions. The implementation plan now names the final dated immediate-close values.

## Following repair

Next, measure and reduce the browser terrain material program's compilation cost, preserving ordinary/paged terrain, inline fallback, native shader bytes and full-picture tolerance. The existing `web_ground_late` and `web_ground_modes` proofs cover those paths. First-picture ground compilation remains the main startup delay in Last light.

Reproduce the timeline with `node tools/web/last-light-startup.mjs DELIVERY
GENERATED_REGISTRY.blood REPORT.json` under the card lock. `--no-catalogue`
omits the quiescence observation. Without it, an idle effect bank may still be preparing when a sample ends. `title-startup-pairs.mjs BEFORE
AFTER REPORT.json` runs three alternating pairs; `--settle-close` selects the
completed-cache protocol. The Edge helper exposes its existing browser-level
CDP connection only to these test callbacks for isolated process CPU counters.
