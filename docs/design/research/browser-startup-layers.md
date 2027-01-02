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

## Following repairs

Next, stop preparing dormant/disabled variants and retain demand-driven option
transitions with a present picture. Then measure and reduce the browser
terrain material program's compilation cost, preserving both ordinary/paged
terrain, inline fallback, native shader bytes and full-picture tolerance.
The existing `web_ground_late` and `web_ground_modes` proofs cover those paths.
Full repository verification remains pending CI.

Reproduce the timeline with `node tools/web/last-light-startup.mjs DELIVERY
GENERATED_REGISTRY.blood REPORT.json` under the card lock. `--no-catalogue`
omits the long dormant-program observation. `title-startup-pairs.mjs BEFORE
AFTER REPORT.json` runs three alternating pairs; `--settle-close` selects the
completed-cache protocol. The Edge helper exposes its existing browser-level
CDP connection only to these test callbacks for isolated process CPU counters.
