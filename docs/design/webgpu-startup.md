# Browser pipeline startup

The frozen fresh 3D starter delivery was built from
`3f05815f48b2f4169d5e001206df230593eca992d2d5f79d3dac7eab06dc819d`.
It uses the ordinary desktop main, Dynamic Low and Film. No shader, game,
quality or tolerance changes were made for these measurements.

## First picture

Three private muted headless Edge profiles, each followed by a warm navigation
in that same profile, at 480 by 270. A local HTTP server serves identity
responses with `max-age=3600`. Cold means a new browser profile; system and
driver caches were not cleared. Each observation is the first completed
surface submission after one manual game step. Every run held the shared
card turn. These samples do not measure an Internet download.

| Profile | Cold first picture, ms | Warm first picture, ms |
|---|---:|---:|
| 1 | 16112.9 | 871.6 |
| 2 | 18186.9 | 1174.3 |
| 3 | 18022.8 | 908.1 |
| Median | 18022.8 | 908.1 |

In the first cold sample, the wasm response took 19.7 ms and instantiation
8.6 ms. Adapter creation took 208.6 ms and device creation 420.6 ms. The host
was ready at 902.7 ms; recording the first game step took 103.7 ms. The frame
requested 74 shader handles, 48 distinct WGSL bodies, and 49 pipelines:
25 graphics and 24 compute. The total requested shader text was 951277
characters, counting duplicate handles. Calls returned quickly, while
completion waited for browser and driver compilation.

## Individual requests

`pipeline-profile.mjs capture` records the actual full pipeline descriptors and
WGSL without compiling or presenting. The following diagnostic pass creates
each request alone in a fresh profile and device, using
`createRenderPipelineAsync` or `createComputePipelineAsync`. Each row is one
sample, so small differences between rows should not be treated as rankings.
Module characters include both stages of a graphics pipeline. Compilation time
includes module construction through the resolved pipeline promise and excludes
adapter/device creation. Duplicate shader names have different fixed state.

| Request | Vertex / compute | Fragment | WGSL characters | Isolated compile, ms |
|---:|---|---|---:|---:|
| 0 | flat_vs | flat_fs | 10037 | 138.0 |
| 1 | energy_cs |  | 3081 | 60.0 |
| 2 | environment_cs |  | 5416 | 85.2 |
| 3 | grade_cs |  | 3756 | 61.7 |
| 4 | added_cs |  | 1828 | 38.2 |
| 5 | lists_cs |  | 8505 | 127.3 |
| 6 | picks_cs |  | 9940 | 178.1 |
| 7 | field_rays_cs |  | 41843 | 1929.9 |
| 8 | field_light_cs |  | 15617 | 209.3 |
| 9 | field_reach_cs |  | 15950 | 257.5 |
| 10 | forget_cs |  | 486 | 35.7 |
| 11 | field_back_cs |  | 890 | 34.4 |
| 12 | rigid_shadow_vs |  | 2484 | 51.6 |
| 13 | bent_shadow_vs |  | 3686 | 89.6 |
| 14 | rigid_shadow_vs |  | 2484 | 58.0 |
| 15 | bent_shadow_vs |  | 3686 | 101.9 |
| 16 | rigid_vs | solid_fs | 46618 | 1373.3 |
| 17 | bent_vs | solid_fs | 47993 | 1393.8 |
| 18 | rigid_vs | cut_fs | 47254 | 1300.8 |
| 19 | bent_vs | cut_fs | 48629 | 1366.9 |
| 20 | rigid_vs | solid_fs | 46618 | 1245.3 |
| 21 | bent_vs | solid_fs | 47993 | 1277.1 |
| 22 | rigid_vs | cut_fs | 47254 | 1303.6 |
| 23 | bent_vs | cut_fs | 48629 | 1529.6 |
| 24 | depth_cs |  | 5253 | 80.3 |
| 25 | near_lists_cs |  | 8451 | 104.1 |
| 26 | shade_rays_cs |  | 56922 | 1353.4 |
| 27 | shade_steady_cs |  | 30981 | 315.8 |
| 28 | shade_smooth_cs |  | 14995 | 181.8 |
| 29 | cover_vs | direct_fs | 68306 | 2037.0 |
| 30 | cover_vs | direct_rays_fs | 71866 | 2589.6 |
| 31 | openness_cs |  | 12497 | 171.2 |
| 32 | steady_open_cs |  | 11909 | 156.1 |
| 33 | cover_vs | around_fs | 26809 | 731.7 |
| 34 | cover_vs | dark_fs | 1135 | 28.4 |
| 35 | rays_cs |  | 16799 | 203.4 |
| 36 | mirror_cs |  | 13312 | 220.2 |
| 37 | cover_vs | reflect_fs | 12431 | 138.1 |
| 38 | cover_vs | combine_fs | 1120 | 50.1 |
| 39 | cover_vs | sky_fs | 3214 | 58.9 |
| 40 | cover_vs | before_fs | 1103 | 50.1 |
| 41 | meter_clear_cs |  | 221 | 25.4 |
| 42 | meter_count_cs |  | 2126 | 42.2 |
| 43 | meter_cs |  | 3747 | 145.9 |
| 44 | steady_cs |  | 39594 | 646.8 |
| 45 | cover_vs | glow_down_fs | 2752 | 71.5 |
| 46 | cover_vs | glow_up_fs | 1691 | 54.1 |
| 47 | cover_vs | film_fs | 8502 | 110.3 |
| 48 | screen_vs | screen_fs | 13104 | 211.7 |

The largest representative requests were repeated twice more, in new profiles.
The original observation is included below; each row therefore has three samples.

| Request | Shader | Compile samples, ms | Median, ms |
|---:|---|---|---:|
| 7 | field_rays_cs | 1929.9, 1668.8, 2008.7 | 1929.9 |
| 16 | solid_fs | 1373.3, 1020.4, 1201.8 | 1201.8 |
| 17 | solid_fs | 1393.8, 1128.4, 987.6 | 1128.4 |
| 29 | direct_fs | 2037.0, 1749.5, 1928.0 | 1928.0 |
| 30 | direct_rays_fs | 2589.6, 1907.7, 2225.6 | 2225.6 |

## All requests together

The same complete 49 requests were then started together with the async methods
in each of three fresh profiles. This test compiles pipelines only; it does not
draw a picture. Each run held a separate shared card turn.

| Run | Adapter and device, ms | All 49 compiled, ms |
|---:|---:|---:|
| 1 | 734.2 | 2718.7 |
| 2 | 641.7 | 2749.3 |
| 3 | 720.5 | 2359.4 |

The browser does compile these async requests in parallel. This bounds a useful
change before any shader rewrite: submit prepared pipeline requests
asynchronously, draw basic lighting while Dynamic is pending, then change once
with temporal history reset. The shared `render.Prepares` First/Later/Last
inventory owns that order. This experiment adds no second preparation schema.
The measured async batch is not evidence that the game already reaches the
three-second cold first-picture target. That needs the integrated host and
another repeated first-picture measurement. Warm startup already meets its
1.5-second target on this machine.

Slang already emits one entry and reachable code per WGSL body. Name shortening
or whitespace changes may reduce bytes, but their effect on compiler time has
not been measured. Native shader payloads stay unchanged.

## Shared lighting readiness

Dynamic now contributes its ordinary pipeline factories to the existing
`render.Prepares` chain. Active lighting is Later; disabled ray/bounce choices,
glass variants and volume lighting are Last. A scene containing glass checks
its glass variants too. The core First shadow specifications remain First
when they coincide with lamp-map specifications.

For hosts that request preparation, a lightweight pass checks those active
requests in the same GPU cache while the core draws basic lighting. It enables
Dynamic on a following frame only when they have finished, with one cut passed
to other temporal layers. Hosts that do not request preparation keep the old
drawing path. The default low-storage fallback still uses basic lighting.

While basic lighting is visible, the same readiness pass takes the arriving CPU
model geometry for the existing incremental tree builder. Opening the full GPU
kit preserves those trees. This avoids a synchronous GPU readback when Dynamic
starts; the transition regression runs with such readbacks refused.

All 206 light/render package tests pass. The transition regression also observes
the cut from another provided layer, independently of texture reallocation.
Four deliberate faults are caught: missing basic fallback, missing lighting
cut, premature readiness and active lighting assigned to First. This is a
simulation proof of scheduling and history; the integrated browser still needs
new repeated loading, basic-picture and full-light timestamps and picture checks.

## Ordinary player loop, before recovery integration

These runs use the same fresh starter with the real requestAnimationFrame loop,
muted Edge at 480 by 270, and a shared card turn. CPU geometry is kept while
basic lighting draws. A successful draw-and-submit message distinguishes a game
picture from loading; the actual direct-light draw identifies full Dynamic.
Times below are GPU completion relative to navigation. Compositor cadence is
recorded separately with CDP screencast frames; it is not a physical display
measurement. Each fresh profile has one cold visit and a same-profile warm
visit immediately after closing at full light plus one second.

### All preparation phases started together

| Profile | Cache | Loading, ms | First game, ms | Full light, ms | Basic to full compositor gap, ms |
|---:|---|---:|---:|---:|---:|
| 1 | cold | 1203.0 | 3806.7 | 5617.6 | 16.8 |
| 1 | warm | 470.2 | 2445.8 | 2445.8 | no separate basic picture |
| 2 | cold | 1247.4 | 3493.8 | 5381.7 | 33.3 |
| 2 | warm | 615.0 | 2353.7 | 2353.7 | no separate basic picture |
| 3 | cold | 1096.8 | 3499.5 | 5372.4 | 16.8 |
| 3 | warm | 485.5 | 2244.0 | 2244.0 | no separate basic picture |

### First, then Later; Last after two seconds of game pictures

| Profile | Cache | Loading, ms | First game, ms | Full light, ms | Basic to full compositor gap, ms |
|---:|---|---:|---:|---:|---:|
| 1 | cold | 1036.3 | 2810.7 | 5458.1 | 233.3 |
| 1 | warm | 2949.1 | 4693.7 | 7121.8 | 250.0 |
| 2 | cold | 1051.5 | 2870.4 | 5693.4 | 199.9 |
| 2 | warm | 2261.2 | 4001.9 | 6672.1 | 216.6 |
| 3 | cold | 1206.9 | 3400.4 | 6395.1 | 250.0 |
| 3 | warm | 2409.8 | 4236.6 | 7138.7 | 233.3 |

The initial phase gate reduces the median cold game time from 3499.5 to
2870.4 ms, but its Last work overlaps the full-light change, with compositor
gaps of about 200 to 250 ms. Immediate warm reloads are worse too: loading
itself takes 2.3 to 2.95 seconds. The trace shows most of that delay before the
new adapter request, while the preceding page had optional compilation pending.
This is a pending-work reload case, not evidence that the actual adapter call
itself takes those seconds. Both datasets remain part of the evidence.

The next scheduling change must keep optional Last work modest and separated
from full-light startup, and the renderer must request only solid variants that
its visible pieces use. Until the resulting measurements and picture proof are
in, the startup targets remain unproven.


### Modest optional work

The next implementation keeps the existing inventory and processes only its
front unfinished Last request. First and Later can still compile in parallel.
Last begins after two seconds of successful active-ready game pictures; one
request must finish before another starts, followed by at least one second of
quiet play. A frame taking more than 33 ms or a gap over 100 ms restarts the
quiet interval. Hidden or closed pages create no prepared modules or pipelines.
Unused opaque and multisample solid kinds move to Last. The normal drawing
passes request only visible kinds and retain the rest of the picture while a
new kind prepares. First-scene hints read loaded mesh metadata, including a
custom mesh under a built-in path; unknown arrivals keep a conservative set.

The five scheduling controls reject an early Last start, a missing quiet gap,
parallel optional requests, a missing resume pause and hidden-page compilation.
The four solid controls reject eager invisible kinds, a propagated wait that
loses the frame, a missing safe two-sided substitute and wrong loaded-mesh hints.
The resulting ordinary-loop timings follow below.


### Quiet workstation, visible solids and modest Last

Measured source: `163c7420b9fd6c87322e1b082e9a883969cec8ffa5a500198f15b70d56a3a0af`.
The already-built starter was held unchanged while the coordinator and three
other workers stopped their builds and tests. Total CPU usage was sampled once
per second for five seconds before the card turn: mean 3.32%, maximum 5.71%.
Afterwards the same sample was 6.75% mean and 11.56% maximum. The GPU scheduler
held each measured run. No system or driver cache was cleared.

Three exploratory cold/warm pairs preceded six final fresh-profile pairs. Each
final profile had one cold visit and one same-profile warm visit. Odd profiles
closed immediately after the observer detected full light; even profiles closed
one second later. The table contains the six final pairs, without selecting or
removing samples. Every visit constructed 63 distinct shader bodies before
closing. Earlier broad preparation constructed 86.

| Profile | Cache | Close after full, ms | Loading, ms | First game, ms | Full light, ms | Basic to full compositor gap, ms |
|---:|---|---:|---:|---:|---:|---:|
| 1 | cold | 0 | 1065.9 | 2429.7 | 4577.4 | 16.7 |
| 1 | warm | 0 | 275.2 | 361.5 | 449.6 | 16.7 |
| 2 | cold | 1000 | 942.9 | 2406.0 | 4952.0 | 17.9 |
| 2 | warm | 1000 | 297.7 | 400.4 | 477.5 | 16.7 |
| 3 | cold | 0 | 1175.4 | 2636.6 | 4933.0 | 17.0 |
| 3 | warm | 0 | 238.0 | 308.6 | 395.3 | 16.7 |
| 4 | cold | 1000 | 933.0 | 2260.8 | 4324.7 | 16.7 |
| 4 | warm | 1000 | 198.8 | 283.3 | 369.9 | 16.7 |
| 5 | cold | 0 | 888.8 | 2276.9 | 4454.2 | 16.7 |
| 5 | warm | 0 | 236.3 | 319.9 | 408.1 | 16.7 |
| 6 | cold | 1000 | 917.1 | 2310.4 | 4643.5 | 16.9 |
| 6 | warm | 1000 | 315.2 | 423.1 | 501.7 | 16.8 |

Cold medians are 2358.20 ms for the first game and 4610.45 ms for full light.
Warm medians are 340.70 ms and 428.85 ms. Immediate-close warm visits have a
319.90 ms first-game median, ranging from 308.6 to 361.5 ms. The full-plus-one-
second visits have a 400.40 ms median, ranging from 283.3 to 423.1 ms. The largest
observed basic-to-full compositor gap across the twelve visits is 17.883 ms.
These meet the 3 s cold, about 5.5 s full, 0.9 s warm and 100 ms transition targets
for this starter, adapter and browser, before recovery/caption integration.

A fast warm visit puts its loading period inside the broad one-second window
around full light. That window contains 133 to 167 ms gaps which end before
the first basic picture. They remain in the raw compositor timestamps and the
reported wide-window maximum. The transition metric starts at the first
observed basic game compositor frame and measures consecutive frames from
there, so it does not label a loading pause as a basic-to-full pause. A visit
with no separately observed basic compositor frame reports no transition gap.
CDP screencast cadence remains a compositor proxy, not a physical display
measurement. Recovery/caption integration, its repeated timing and fixed-time
full-light picture comparison are still pending on this measured source.


### Recovery and caption integration checks

The joined recovery/caption integration keeps preparation module parsing and
pipeline promises outside foreground validation waits. A published async
pipeline owns its complete descriptor and starts unvalidated, so its first
actual use follows the guarded presentation path. Ordinary frames keep the
direct canvas path. The message table keeps preparation at 11 and reading at
12; window requests remain 10.

The combined actual Edge regression destroys the device with 27 pipeline
tickets pending. Every old ticket stays unpublished, old objects are cleared,
full light returns, and the raw serialized world and clock are unchanged. Its
first full-light use is guarded. Dynamic first enters its still-world path at
120 unchanged frames, so the proof exercises that path for 128 redraws,
recording the expected first-use guard for `field_back_cs`, before requiring
zero guarded of 200 subsequent ordinary redraws. GPU and developer errors are
both zero. The initial diagnostic with only three warmup redraws saw that
proper first-use guard at measured frame 117; it was not an ordinary steady
frame or a recurring validation wait.

The recovery picture proof reports zero changed pixels for device destruction,
a late incompatible target pipeline while holding the previous picture, and
the rebuilt picture, each at 480 by 270. The accessibility proof reports nine
native/Edge checkpoints at 640 by 360, zero pixels over six channel levels,
and maximum channel difference one. Greek caption recovery preserves the
live world and clock. Removing captions changes 106706 pixels; removing
reading fails the expected accessible text. Browser probes wait for an actual
complete picture by redrawing the same cached scene while preparation waits;
they do not add simulation steps to the native input recording.

The merged JS suites pass 21 tests. Three explicit controls reject skipping
async first-use validation, putting compilation into foreground pending work,
and publishing an old-device result. The web and tool package run passes 133
tests with one Linux-only case skipped. Native full CI remains pending.
Merged first-picture timings follow below. The complete Edge shader audit remains next.


### Combined renderer, measured through canvas presentation

Measured engine source: `48c7761d57517bff456dc6f176c10a96360185a6c3c8d7c1e90817d433890baa`.
The recovery renderer first validates a new picture offscreen, then submits a
canvas copy. The observer now carries the actual draw entries into that copy
and times its GPU completion. An earlier three-pair and six-pair offscreen
trace remain diagnostic evidence; they are not the final presentation numbers.
A separate one-pair observer check preceded the six final pairs below. Every
first-game timestamp in the final data is verified against a canvas-copy submit.

The first five-second CPU sample averaged 17.65% but rose to 22.68%, so the run
waited. The accepted five-second sample averaged 13.92%, with maximum 18.19%.
After the complete interval it averaged 4.97%, with maximum 10.21%. Other workers
held new CPU jobs; each browser run held the shared GPU turn. Sampling, identity
HTTP cache, viewport and fresh-profile order match the previous six-pair run.

| Profile | Cache | Close after full, ms | Loading, ms | First game, ms | Full light, ms | Basic to full compositor gap, ms |
|---:|---|---:|---:|---:|---:|---:|
| 1 | cold | 0 | 1090.6 | 2354.2 | 4556.1 | 66.6 |
| 1 | warm | 0 | 384.2 | 447.4 | 543.8 | 33.3 |
| 2 | cold | 1000 | 1146.3 | 2545.4 | 4684.8 | 33.3 |
| 2 | warm | 1000 | 296.0 | 383.5 | 482.3 | 33.3 |
| 3 | cold | 0 | 897.9 | 2096.6 | 4162.3 | 33.3 |
| 3 | warm | 0 | 284.7 | 357.7 | 453.7 | 33.4 |
| 4 | cold | 1000 | 1116.6 | 2433.0 | 4437.1 | 50.0 |
| 4 | warm | 1000 | 304.3 | 381.0 | 481.6 | 33.3 |
| 5 | cold | 0 | 984.3 | 2276.7 | 4564.7 | 66.7 |
| 5 | warm | 0 | 313.1 | 403.7 | 501.4 | 33.2 |
| 6 | cold | 1000 | 1083.7 | 2415.7 | 4509.8 | 66.7 |
| 6 | warm | 1000 | 229.3 | 316.4 | 443.7 | 33.4 |

The combined cold medians are 2384.95 ms for the game and 4532.95 ms for full
light. Warm medians are 382.25 ms and 481.95 ms. Immediate-close warm visits have
a 403.70 ms game median, ranging from 357.7 to 447.4 ms; full-plus-one-second
visits have a 381.00 ms median, ranging from 316.4 to 383.5 ms. The largest
basic-to-full compositor gap across twelve visits is 66.667 ms. All requested
startup and transition targets still pass after recovery and captions. This
remains one unchanged starter on the measured adapter/browser, with compositor
cadence used as a presentation proxy and no physical-display timing claim.
