# A lit sea while its detailed horizon prepares

The far sea now follows the environment light while its detailed program
prepares. In a controlled high view, its largest RGB mean error is **2.28% by
day, 6.58% at sunset and 3.67% at night**, below the requested 10% of full scale.
Changing wind, colour or level preserves the 300 ms arrival fade. This follows
[the original startup repair](sea-browser-arrival.md) at `8e829585`.

## The view really covers the far water

The calm camera is at `(0, 65536, 0)`, looking slightly down toward
`(0, -0.75, 1000000)`. Wind is zero. It uses the ordinary sky, no Outdoors fog
volume, zero authored fog, and `lens.Look.plain()` to fix metering and remove
glow and sharpening. Day is 12 h, sunset 18.5 h and night 0 h; scene exposure
is 1, 1 and 8 respectively. These are diagnostic generated copies of Last
light; authored game source is unchanged.

A separate witness visit replaces the real mean fragment's colour with
magenta under a uniform condition. It preserves geometry, depth rejection,
resource use and pipeline layout. Eroding its visible region by two pixels
leaves **482,782 of 921,600 pixels (52.4%)**, bounds `(2,322)`–`(1277,717)`.
Every before/after phase has that same mask. See [the witness](sea-horizon-followup/far-mask.png)
and [fixture settings](sea-horizon-followup/fixture.jsonl).

The real detailed completion is held, then released. Driver time alone picks
0, 150 and 300 ms, corresponding to 0%, 50% and 100%. Each point gets 180
zero-time frames to settle temporal history. Saved world, game clock, camera
and physical exposure remain fixed. Browser and GPU error lists are empty.

Error is the largest absolute difference between the three **band mean RGB
channels**, divided by 255, measured in the displayed PNG. It is not a bound
on individual pixels or linear-light radiance.

| Phase | Unlit mean → full | Lit mean → full | Lit fade pictures |
| --- | ---: | ---: | --- |
| Day | 44.11% | **2.28%** | [0%](sea-horizon-followup/after-day-0.png), [50%](sea-horizon-followup/after-day-50.png), [100%](sea-horizon-followup/after-day-100.png) |
| Sunset | 60.39% | **6.58%** | [0%](sea-horizon-followup/after-sunset-0.png), [50%](sea-horizon-followup/after-sunset-50.png), [100%](sea-horizon-followup/after-sunset-100.png) |
| Night, exposure 8 | 29.28% | **3.67%** | [0%](sea-horizon-followup/after-night-0.png), [50%](sea-horizon-followup/after-night-50.png), [100%](sea-horizon-followup/after-night-100.png) |

[colour.jsonl](sea-horizon-followup/colour.jsonl) retains all means and hashes.
The six `before/after-{day,sunset,night}.jsonl` files retain frame packets,
uniforms and capture hashes; their matching 0/50/100 PNGs include the unlit
control too.

The high coordinates also exposed cancellation in
`world_at(frame, uv, 1) - frame.eye.xyz`: a compiler change could shift the
apparent horizon about 78 pixels. The browser now uses the homogeneous
depth-zero direction from `frame.from_clip`. Both lighting controls use that
stable direction. Thus the unlit control changes only the mean lighting,
rather than comparing against the old unstable high-camera silhouette.
Their full reference band means agree within 0.013 of an 8-bit channel.
The native full-horizon expression is unchanged.

## A small program, with continuous arrival

The mean uses one blurred environment reflection, flat-water Fresnel from
the material IOR, the same even sky light, inexpensive body scattering,
uniform sun light, exposure, material glow and existing fog. It does not
call the full reflection, shadow or wave optics path.

`SeaArrival` resets for another graphics device or after a picture without
a valid sea. It records current sea settings while retaining its start time
as wind, colour and level change. The new regression changes all three
repeatedly during the fade and reaches 50% at 150 ms, then 100% at 300 ms.
The renderer test also draws a picture without sea and verifies state clears.

One instrumented fresh-profile startup pair, in seconds:

| Event | Before | After |
| --- | ---: | ---: |
| First game picture | 3.9039 | 3.7442 |
| Usable title | 4.0337 | 3.8585 |
| Mean-horizon request → completion | 0.1589 | 0.2002 |
| Near-sea request → completion | 2.1474 | 2.1483 |

Both visits accept an actual Play click and present a complete Play picture.
The lit mean remains much smaller than the last initial job. The near-sea
wait is effectively unchanged in this pair. Instrumentation and normal
machine variation make this a sanity check, not a replacement for the
original three-pair **2.985 s** usable-title median.
[startup.jsonl](sea-horizon-followup/startup.jsonl) records source hashes,
requests, completions and picture events.

## The near sea: one shared gradient call

A short search tried a loop over the four gradient corners, a loop over the
four reflection-support samples, both loops, and an even-light cache. The
cache produced identical WGSL. Initial isolated compile times were 2.2004 s
original, 1.9651 s gradient loop, 1.9692 s support loop and 1.9328 s both.
Only the smallest change, the gradient loop, is shipped. It keeps the same
hashes, corners and interpolation order, with one browser call site for the
gradient hash. Native source retains the four original explicit calls.

Three alternating isolated pairs, seconds:

| Pair / order | Original | Gradient loop |
| --- | ---: | ---: |
| 1: original first | 2.0480 | 2.0064 |
| 2: loop first | 2.1783 | 2.0607 |
| 3: original first | 2.2047 | 1.8727 |
| Median | **2.1783** | **2.0064** |

That is a **7.9% isolated compile reduction** on this machine, with no
established startup improvement. The search took well under the one-hour
limit. Further gains would need profiling of the remaining reflection and
lighting paths and more startup pairs; no broader optics rewrite is included.
[near-compile.jsonl](sea-horizon-followup/near-compile.jsonl) contains every
search/pair result and source hash, including alternatives not shipped.
[near-requests.jsonl](sea-horizon-followup/near-requests.jsonl) keeps the six
exact original/selected descriptors for isolated replay.

One sequential running-cost pair used actual Last light Play at 1280×720,
native quality, full sky, ground, near sea and full horizon: 60 warmup,
60 CPU and 60 GPU samples per visit. True GPU medians were **5.785536 →
4.830704 ms**. CPU upper-middle values were 6.0 → 5.2 ms. No regression was
observed; a single pair does not establish a general or causal frame-speed
gain. [running-cost.jsonl](sea-horizon-followup/running-cost.jsonl) retains
each sample, completed-picture metadata, errors and delivery hashes.
All timing ran sequentially through `card.py`; no other own heavy job or
picture proof overlapped it. Profiles were fresh, hidden and muted; system
and driver caches were retained.

## Full pictures and checks

Matched completed pictures keep identical camera and frame uniforms. The
title differs by at most 9/255, with **7 / 921,600** pixels beyond 6/255;
rough sea differs by at most 4/255, with **zero** beyond 6/255. Both pass the
existing tolerance of one pixel in 1,000. World differences are only the
recorded UI/render presentation counters. See [pictures.jsonl](sea-horizon-followup/pictures.jsonl)
and matching before/after PNGs and world JSON.

All **36 existing full native payloads are byte-identical**. Only the two
native mean-program payloads change; native admission continues to use the
full surface. There are still 19 entries and 38 native constants.
[native-payloads.jsonl](sea-horizon-followup/native-payloads.jsonl) records
every before/after hash and length.

Whole root `blood check`, all **60 liquid tests**, `python docs/api.py --check`,
the shader stamp check and `git diff --check` pass. Full cross-platform
verification remains **pending CI**. [checks.jsonl](sea-horizon-followup/checks.jsonl)
records that boundary; [manifest.jsonl](sea-horizon-followup/manifest.jsonl)
hashes the evidence files. Recorded source HEADs name the base `8e829585`;
the after delivery hashes identify this follow-up before its commit.

## Reproduce the high view

First make Last light's normal browser delivery with
`sack build examples/last_light --web`.
With the pinned Blood compiler on PATH, run from the repository root:

```sh
python tools/web/sea-horizon-views.py build/.web/last_light build/web/last_light .scratch/high-lit
python tools/web/sea-horizon-views.py build/.web/last_light build/web/last_light .scratch/high-unlit --unlit-control
node tools/web/sea-horizon-prove.mjs .scratch/high-lit/day .scratch/high-lit/day-proof --require-colour
node tools/web/sea-horizon-prove.mjs .scratch/high-lit/sunset .scratch/high-lit/sunset-proof --require-colour
node tools/web/sea-horizon-prove.mjs .scratch/high-lit/night .scratch/high-lit/night-proof --require-colour
```

Run the same proof against the three `high-unlit` directories without
`--require-colour` to retain the failing lighting control. The view builder
restores generated source in `finally`; it never edits authored game source.
`--blood` can name a compiler, and `SLANGC` can name the pinned Slang compiler
for the unlit control. The portable builder follows the fixture procedure
used for these captures; its CLI and the proof tool syntax were checked.

For timing, use the existing `pipeline-profile.mjs isolated`,
`last-light-startup.mjs --cold-only --title-only --click-play` and
`frame-cost.mjs --play --require compose_fs,ground_layer_fs,liquid_sea_fs,liquid_sea_horizon_fs`
with the arguments in their headers. Convert the request JSONL to a JSON
array before passing it to `pipeline-profile.mjs`. Acquire the shared
`card.py` turn before timing and retain fresh profiles and alternating order.
