# Terrain before full browser materials

Browser terrain now shows each layer's average colour in the first picture,
while the full material programs prepare. The first picture, a game's title
and its updates no longer depend on those programs. Once they arrive, colour,
normal relief and roughness blend in over 300 ms of presentation time.
This follows the separate [material-loop repair](ground-browser-compile.md).

## The first surface and its switch

The small ordinary and paged mean programs share the full material's height,
slope and painted-weight functions. Each layer retains its own tint and samples
its own colour texture's final mip, in linear light. This is the same mean that
anchors the full shader's scale and scatter operations. A missing colour map
uses that layer's tint. Mean height maps retain the existing seam rule, and the
broad colour modulation stays the same. A hillside does not become one global
`Style.color` while it waits.

Asynchronous hosts put the mean family in First and full material families in
Later. Geometry, near and far shadows, and numeric-image conversion still have
to be ready together before a terrain family is admitted. Full and top-only
materials keep the same geometry and shadow admission. Native and exact
pictures prepare the full family directly.

The first full-material frame has blend amount zero and evaluates the same
per-layer mean. A smoothstep reaches the finished material in 300 ms. The timer
lives in retained terrain presentation state, uses the driver's monotonic
clock, and resets with a changed style or device. It does not write the game's
world or time. The existing uniform's unused layered colour-red slot carries
the blend amount; its layout and byte count stay the same.

All 40 existing DXIL/SPIR-V constants across 20 terrain entries retain identical
bytes. Two new mean entries bring the total to 22; the generated layout audit
finds that all 44 uniform declarations fit the actual CPU packets.
[payloads.jsonl](ground-browser-arrival/payloads.jsonl) retains the byte hashes.

## Real pending-program pictures

`tools/web/ground-arrival-prove.mjs` holds the completions of actual asynchronous
full-material compilations, and records fragment uniforms at draw time. It
does not substitute fake material programs. Every case gets a complete mean
picture and eight normal game updates before release, with no synchronous
material creation or GPU errors. Last light leaves Loading, shows its title,
accepts Enter into Play, and advances from tick 0 to tick 5 while completions
remain held.

The transition uses ordinary player frames with zero elapsed game time. The
world and game clock stay fixed. The engine's picture counter and the title
UI's picture counter advance normally; those two presentation counters are
explicitly excluded from the saved-state comparison. Cached recovery redraws
were unsuitable for this visual proof because they could retain an earlier
composited picture. Screenshots wait for GPU completion and two compositor
frames, and the textured case must visibly gain detail before it can pass.

Before release, a consecutive mean-to-mean picture is captured as a control.
The first full-material frame must have blend amount exactly zero. The test
allows at most one extra pixel in 1,000 beyond the control's 6/255 differences,
plus at most 0.1/255 extra mean channel difference. This separates material
arrival from temporal antialiasing and paged-edge variation. The final native
picture threshold is unchanged.

All pictures below are 480 by 270. Signed mean changes use 8-bit channel units,
so `0.010` means 0.010/255, not one percent.

| Case | Control pixels beyond 6/255 | Switch pixels beyond 6/255 | Switch mean channel change |
| --- | ---: | ---: | ---: |
| Ordinary, full | 0 | 0 | -0.0018 |
| Ordinary, baseline | 0 | 0 | +0.0003 |
| Paged, full | 563 | 668 | +0.0104 |
| Paged, baseline | 892 | 588 | -0.0008 |
| Four textured layers, full | 3 | 1 | +0.0031 |
| Four textured layers, baseline | 1 | 3 | +0.0023 |
| Last light, full | 333 | 281 | -0.0036 |
| Last light, baseline | 308 | 294 | +0.0056 |

The switch adds no visible brightness step above the ordinary frame variation.
The textured terrain visibly gains its small colour marks and normal relief
during the blend. The initial layer colours and the hillside's material bands
remain in place. Every recorded transition frame is complete, the blend amounts
are monotonic from zero to one, and picture counters continue advancing.

[arrival.jsonl](ground-browser-arrival/arrival.jsonl) retains the case facts,
controls and each recorded frame. The [mean picture](ground-browser-arrival/textured-mean.png)
and [full material picture](ground-browser-arrival/textured-full.png) show the
four-texture fixture. These are workstation Edge checks; there is no physical
phone claim.

## First picture and usable title

Three alternating before/after rounds ran inside one `card.py 2` turn, without
another GPU proof or heavy CPU job from this slice. Each mode and round opens
a fresh muted Edge profile, followed by its same-profile warm HTTP-cache visit.
System and driver caches remain intact. Both deliveries use the same Last light
game, 1280 by 720 native scene quality and normal player frames. The diagnostic
inspects title widgets every 100 ms and clicks the actual Play button. Every
click enters Play, and every visit has no game or GPU error.

| Median of three visits | Before | Mean-first terrain |
| --- | ---: | ---: |
| Cold first complete game picture | 5.311 s | 4.458 s |
| Cold painted, usable title | 5.389 s | 4.562 s |
| Warm first complete game picture | 0.884 s | 0.987 s |
| Warm painted, usable title | 1.015 s | 1.107 s |

The cold median saves about 0.85 s for the picture and 0.83 s for the title.
Warm medians rise by 0.103 s and 0.091 s, respectively, with overlapping sample
ranges. The extra mean program is First even when the driver's full-material
cache is warm. This is a cold-start improvement and a readiness separation,
not an improvement in every cache state. Actual first-picture entries are
`ground_layer_fs` before and `ground_mean_fs` after, in all six visits each.
[startup.jsonl](ground-browser-arrival/startup.jsonl) retains all 12 visits,
delivery hashes, actual entries, pending requests at the title, and the method.

## Finished pictures and checks

The final browser material keeps the native picture:

- All seven four-texture terrain pictures are pixel-exact, including dig,
  paint, retained pictures and device recovery.
- Last light day/rain/dusk/night differences beyond 6/255 are 27/19/49/27 pixels
  under full limits and 3/3/2/0 under baseline limits. Each picture has 921,600
  pixels; the unchanged limit is 921 differing pixels.
- Four focused preparation, admission, timer and uniform tests pass. Pending
  material drawing has no synchronous pipeline misses in the scheduled simulator.
- The whole root `blood check` and the generated terrain layout audit pass.
  Full verification remains pending CI.

[final-pictures.jsonl](ground-browser-arrival/final-pictures.jsonl) retains the
15 native comparisons. The browser proofs use the ordinary host, loaded images,
full/baseline limits and real completed pipelines. No shader approximation is
used for the final native comparisons.
