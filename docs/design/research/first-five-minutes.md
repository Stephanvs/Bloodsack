# First play, weather changes and frame hitches

Measured on 2027-01-02, from `073ad17c`, with Blood 0.0.30. Both sides
use that same engine base. Later changes on `swarm/joined`, including the
flat-game `render.has_space` repair, are outside this comparison.

The engine now keeps compatible frame textures when a pass is inserted,
discards confirmed empty effect history, and starts a first effects card
from the current loan after its asynchronous programs arrive. A burst after
an empty loan keeps its actual birth jobs, including one-shot emitters.
Browser audio device creation overlaps loading validation. Automatic continuation snapshots
wait for idle room, bounded by one second; explicit saves remain immediate.
No game option or authored game source changed.

## The repeated causes

1. `Frame.fits` compared the complete resource needs, including the indices
   of their producing and last consuming passes. A change to weather inserted
   passes, shifted these indices, and rebuilt all 52 frame textures. The
   replacement compares allocation descriptions, uses and the actual alias
   slot mapping. Changed keyed pass definitions still invalidate their cached
   result. Changes that alter alias safety or texture uses still reallocate.
2. Scenery kept empty simulation loans while its effect pass was absent.
   A later rain return replayed as many as 1,157 steps in one frame. It now
   forgets steps only after the stage reports no live actors, including their
   particle lifetime tails. A subsequent burst begins anew on the card.
3. Before the first card existed, an optional program wait accumulated live
   steps too. In the intermediate repair, its first arrival replayed 88 steps
   and applied 2,421 binding groups: 53.4 ms frame CPU, 206.1 ms renderer
   preparation/flush, then a 231.8 ms interval while GPU completion caught up.
   The resulting largest interval was 266.8 ms. A pending first card now
   starts at the current loan, using the existing snapshot/new-card contract:
   particles that flew before it existed are gone; streams fill again. An
   existing card retains every hidden active step. Exact pictures prepare
   synchronously and do not enter this pending path.
4. The first trusted browser gesture synchronously opened an AudioContext.
   Its constructor took 61.7–206.2 ms across Last light baseline visits, and
   a separate Molelight CPU attribution visit measured 77.8 ms. Preparing
   the suspended device behind loading moves this cost before Play. The
   gesture resumes that same context.
5. Molelight's first gameplay frame took 16.7–22.1 ms inside WASM plus
   5.5–6.7 ms for its continuation checkpoint. The score save remains
   immediate, while the larger continuation snapshot uses an idle callback
   with at least 12 ms remaining, or runs by its one-second deadline.

## The remaining cold-start cost

This is a substantial reduction, **not a claim that every interval is below
25 ms**. The first effects card still bakes forty built-in sprite pictures
and sixteen smoke-light pictures, generates their mipmaps, and allocates its
buffers. Browser validation and first GPU execution can still cost roughly
190 ms, followed by another preparation interval. The final table retains
these costs. Later rain returns no longer replay the long quiet history.

A split-bake experiment did not establish the requested first-title bound
and exposed a loading-wait failure: its long visit did not bake the bank
until about 61 seconds. It was discarded. None of its new rendering/VFX APIs, title preparation
or loading gates are in the change. Optimisation stopped at the requested
three-hour research budget, with this cold-start cost unresolved.

## Before and after

The interval is the real frame start-to-start interval, rather than only
CPU work. The browser window starts at the trusted Play gesture, including
its transition and loading; the native window starts at the recorded Enter.
Both include the short ending screen hold. The native final diagnostic dump
picture is excluded. Thus these figures include more than a playing-only
counter. Floating subtraction noise at exactly 25 ms is ignored. Every counted interval over 25 ms has a row in
[slow-frames.jsonl.gz](first-five-minutes/slow-frames.jsonl.gz).

| Game | Backend | Run | Before: worst ms / >25 ms | After: worst ms / >25 ms |
| --- | --- | ---: | ---: | ---: |
| Last light | Edge | 1 | 1264.8 / 33 | **299.8 / 20** |
| Last light | Edge | 2 | 1082.2 / 26 | **254.4 / 9** |
| Last light | Edge | 3 | 1093.7 / 30 | **233.4 / 27** |
| Last light | D3D12 | 1 | 1646.4 / 402 | **81.3 / 22** |
| Last light | D3D12 | 2 | 135.3 / 95 | **18.7 / 0** |
| Last light | D3D12 | 3 | 526.6 / 421 | **158.2 / 1164** |
| Molelight | Edge | 1 | 81.3 / 1 | **17.3 / 0** |
| Molelight | Edge | 2 | 179.9 / 2 | **17.1 / 0** |
| Molelight | Edge | 3 | 118.3 / 2 | **57.1 / 5** |
| Molelight | D3D12 | 1 | 77.2 / 27 | **17.0 / 0** |
| Molelight | D3D12 | 2 | 65.9 / 50 | **17.2 / 0** |
| Molelight | D3D12 | 3 | 48.8 / 45 | **60.6 / 9** |

These are instrumented visits on one workstation, with fresh processes,
fresh Edge profiles and fresh save stores. Persistent system driver caches
were left alone. Cold and warm native startup differ substantially. Each
timing visit owns a fair shared GPU turn of at most 300 seconds. No build,
test or other owned GPU proof runs beside it. Browser instrumentation adds
per-call timers; newer diagnostic and final visits additionally count shader
binding applications and slow calls outside a frame. These extra counters
are identified by the profiler hash where recorded. They increase, rather
than remove, instrumentation work in the after visits.

The third native Last light visit regressed from 421 to 1,164 intervals
over 25 ms, although its maximum fell from 526.6 to 158.2 ms. Its mean
measured frame work was 8.808 ms, versus 2.410 and 1.864 ms in the first
two after visits. The reason for this variation is unresolved; this result
does not establish an across-the-board native improvement.

## Input and attribution

Last light uses [ordinary recorded input](first-five-minutes/last-hand.txt):
title, Enter, pickup, walking, feeding a beacon, jumping, pickup and throwing,
then the ordinary night ending at 180 seconds. The ending dump records at
least one delivered piece of wood. Molelight is an unchanged copy of the newcomer's game Molelight; its game source SHA256 is
`4efd4ac9f990bbc18ccb31fe79890e04b6355317100cd081d5e81437230fbd79`.
Its [ordinary input](first-five-minutes/mole-hand.txt) reaches its ending.
The native recording uses `--hand` and real-time `--measure`, rather than
exact replay, so live asset arrival and program preparation remain active.
Recorded file-completion facts are stripped from Molelight's hand input;
its ordinary input events are unchanged and its assets load normally.

A long start-to-start interval is matched against the **preceding** frame's
CPU and renderer work. Each JSONL row retains the matching resource/pipeline
events and upload counts, memory sizes and phase timings. Browser GC spans
come from the page's main thread in a DevTools trace, aligned by the
`hitch-clock` performance mark; nested V8 details are not summed twice.
CPU-profile attribution visits are diagnostic and excluded from the table.
An observed memory growth, a program request or a short GC overlap is not
by itself proof that it caused the entire interval. Unmatched gaps are
explicitly called `unattributed scheduling/GPU gap`, rather than asserted to
be machine noise. Only repeated locations and repeated measured engine work
support a recurring engine cause.

Native Molelight has considerable visit-to-visit variation at different
gameplay locations. Its lower after counts are reported as observations;
they do not independently prove a fix for every earlier native gap.

The title uses the GPU-complete first-game-picture marker, with fresh profiles. Each title-only visit then moves the pointer through the menu for eight seconds. The +50 ms title bound is not established by these variable visits. The table retains the variation instead of treating the earlier 2.985 s result as a guaranteed boot time. Hover stalls remain part of the unresolved cold preparation cost.

| Pair | Before title s | After title s | Change ms | Hover worst before / after ms |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 3.486 | 3.251 | -234.4 | 158.6 / 195.7 |
| 2 | 3.085 | 2.620 | -464.7 | 217.2 / 187.1 |
| 3 | 3.703 | 3.986 | +282.9 | 262.7 / 209.4 |

[Title samples and hashes](first-five-minutes/title-pairs.jsonl) retain all six observations.

## Native follow-up

Three additional after visits used the exact earlier executable, with one before visit interleaved after the first. Each visit held its own GPU card turn, used a fresh process and save store, and reached the night ending with wood delivered.

| Native follow-up order | Worst ms | Intervals >25 ms | Mean frame work ms | Mean draw ms | Mean update ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1: after | 140.0 | 33 | 2.983 | 2.353 | 0.353 |
| 2: before | 365.0 | 39 | 2.999 | 2.387 | 0.335 |
| 3: after | 67.1 | 86 | 3.677 | 2.888 | 0.426 |
| 4: after | 626.2 | 21 | 2.702 | 2.160 | 0.285 |

The earlier sustained slowdown (1,164 intervals over 25 ms and 8.808 ms mean work) did not return in these three after visits. No further optimisation was attempted for it. This does not identify the cause of the earlier visit.

In that earlier visit, mean draw time was 6.846 ms, versus 1.526–1.906 ms
in its other two after visits; update was 1.113 ms versus 0.191–0.265 ms,
and submission was 0.567 ms versus 0.103–0.176 ms. Most extra measured
work therefore lay in drawing and its driver calls, without finer causal
attribution. The new after visits averaged 2.160–2.888 ms in drawing.

## Ordinary evening sky

At 0, 2, 60 and 500 m, with an ordinary Look, browser and D3D12 desktop sky
are smooth: the largest neighbouring-row central-band mean channel jumps
are 3.091/255 and 3.062/255 respectively; the 39-pixel plateaus appear only
in the diagnostic 65,536 m camera, where analytic sky-ray subtraction loses
precision (64.209/255 browser, 57.254/255 desktop), so this task changes no
sky shader.

The private row measurements retain all 720 row
means for each 1280×720 PNG. Each row averages the central 1,024 pixels;
the reported jump is the largest absolute RGB channel difference from the
previous row. The largest ordinary jump lies on the smooth natural horizon
gradient. The fixture has clear sunset at 18.5 h, no geometry, UI or Outdoors
fog, and the same slightly downward view at every height. The table keeps all measured heights; four representative pictures are public.

| Height | Browser jump /255 | Desktop jump /255 | Pictures |
| ---: | ---: | ---: | --- |
| 0 m | 2.902 | 2.879 | Private captures |
| 2 m | 2.938 | 2.865 | Private captures |
| 60 m | 2.914 | 2.868 | Private captures |
| 500 m | 3.091 | 3.062 | [Edge](first-five-minutes/sky-web-500.png), [desktop](first-five-minutes/sky-native-500.png) |
| 65,536 m | 64.209 | 57.254 | [Edge](first-five-minutes/sky-web-65536.png), [desktop](first-five-minutes/sky-native-65536.png) |

## Browser preparation follow-up, 2027-01-02

Three unchanged visits separated two remaining costs. Hover intervals of
252.9, 169.7 and 217.3 ms coincided with 174–214 ms command batches on
Edge's GPU thread. Detailed Dawn tracing identified serial
`DeviceBase::APICreateShaderModule` parsing for the lighting, ground and sea
inventory, with 35–38 asynchronous pipelines in flight. The preceding
application frames used 6–8 ms CPU and at most 0.1 ms in settlement.

The first beacon's particle burst, about three seconds after Play in the
recording, made the first indirect effect dispatches and draw. Dawn compiled
its own validation shaders on the GPU thread; drawing's validation scope
then waited 172–179 ms. No mapped-buffer wait spanned that interval.
An independent zero-work proof measured 33.1 ms for the first indirect
dispatch and 136.5 ms for the first indirect draw, versus 3.7 ms each on
repeat. The earlier roughly 190 ms attribution was therefore not solely
sprite generation. A later trace also retains a separate roughly 80 ms
first-use stretch/copy cost; it was left outside this repair.

Two browser-only admission limits were tried and **neither is retained**.
The experiments also primed indirect commands during initial loading.
These final three pairs used the same game, WASM and host bytes, fresh Edge
processes and profiles, retained system caches, eight seconds of pointer
movement before trusted Enter, then 35 seconds of ordinary recorded play.
Each pair owned a bounded shared-card turn, with no owned build or other
GPU proof during timing. Only the GPU bridge differed. Times below are
real frame start-to-start intervals; last preparation is measured from
navigation and includes every started asynchronous pipeline.

| Pair | Hover worst ms, control / limit 2 | First five play seconds worst ms, control / limit 2 | Title change ms | Last preparation s, control / limit 2 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 217.4 / 49.8 | 200.1 / 66.7 | +413.7 | 13.85 / 25.91 |
| 2 | 237.1 / 83.6 | 166.7 / 66.6 | +770.1 | 11.66 / 26.93 |
| 3 | 204.9 / 49.9 | 216.7 / 66.8 | +637.0 | 13.07 / 28.36 |

One limit-4 hover visit measured 100.2 ms worst hover, 83.8 ms worst in the
first five play seconds, and 19.01 seconds to the last preparation.

The immediate-Play comparison sent Enter 14, 22 and 32 ms after the
GPU-complete title for the control, limit 2 and limit 4 respectively.
The recording delivered wood and requested the same late beacon effect.
These are the first actual uses of each drawing family, in elapsed play
seconds, rather than the time its pipeline request was submitted.

| First actual drawing | Control | Limit 2 | Limit 4 |
| --- | ---: | ---: | ---: |
| Particles | 5.33 s | 10.70 s | 6.05 s |
| Field lighting | 8.47 s | 17.93 s | 10.73 s |
| Layered ground | 10.00 s | 22.05 s | 14.32 s |
| Sea horizon | 8.37 s | 24.05 s | 16.40 s |
| Longest frame in the same first five seconds | 66.7 ms | 66.6 ms | 67.2 ms |

Snapshots at 5.1, 10, 20 and 34 seconds retained a drawn game picture and
continuing gameplay. At ten seconds the control showed the burning
beacon's particles; limit 2 still showed its plain beacon marker. Mean
ground/sea and simpler lighting remained until their richer families
arrived. All three visits delivered one log and reached rain; limit 2 had
no pending pipelines by the 34-second snapshot.

Both limits stay out because they delay visible drawing beyond the control,
and limit 4 still misses the approximately 50 ms hover bound. Indirect
priming also stays out: all three measured title changes were positive and
failed the startup bar; no post-title action gate or input hold was added.
The prototype GPU bridge and its tests are not part of the engine change.

The separate promotion repair fixes a missing current-frame job being
discarded merely because it was already in the prewarm inventory. It now
enters the existing late-priority list. Eighteen focused native tests passed,
including that promotion and six shared desktop programs completing in one
loading turn. No desktop preparation limit was introduced. These timings
predate that repair and do not claim a measured speedup from promotion alone.
Raw traces, snapshots and experimental deliveries remain in private scratch;
full cross-platform verification remains pending CI.

## Reproduction and checks

Browser delivery: use the normal `sack build GAME --web --out DELIVERY`,
then run:

```text
node tools/web/hitch-prove.mjs DELIVERY RECORDING OUTPUT
```

It launches hidden muted Edge with an isolated profile, drives the normal
page animation loop, dispatches the first Enter as a trusted DevTools input
gesture, then sends the recording's ordinary events at their elapsed-playing-time
offsets. `--cpu` adds a separate CPU attribution profile.

Desktop trace build and one visit:

```text
python tools/platform/hitch-build.py BUILD --tag trace --game last examples/last_light last_light.main --game mole MOLELIGHT_COPY newcomer5.main
python tools/platform/hitch-run.py BUILD/last-native-trace.exe RECORDING OUTPUT
python tools/platform/hitch-run.py BUILD/mole-native-trace.exe RECORDING OUTPUT --assets MOLELIGHT_COPY/assets
```

The builder copies the engine and games into an owned workspace and adds
diagnostic timers there. The engine's platform source stays unchanged.
It records executable and source hashes. Supply the pinned Blood compiler
and platform libraries as for an ordinary build. Run timing commands through
the shared `swarm/card.py` scheduler, one bounded visit at a time.

```text
python tools/web/hitch-report.py TRACE_ROOT PRIVATE_REPORT_ROOT --last-after 6 7 8 --last-native-after 2 3 4 --mole-after 4 5 6 --pack
```

The public report retains one row per interval over 25 ms in a compressed JSONL file.
Raw traces, profiles, ending dumps, sky row streams, fixture archives and the discarded prototype patch remain in the private scratch folder.
Run the packer into private scratch storage; packing is done outside timing turns.

Focused checks passed: three frame-allocation regressions, two empty-stage
regressions, four retained-card tests, and twenty-one browser host/lifecycle
tests. Earlier native ordering/presentation checks also passed. The retained-card test
holds the first programs for sixty gameplay frames and verifies no catch-up
backlog on arrival. The VM cannot run the simulator's host effects and its
randomized ordering case timed out; the required native lane passed.
Full cross-platform verification is pending CI.
