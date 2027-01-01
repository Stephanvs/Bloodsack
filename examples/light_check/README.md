# light_check

Measures `engine/light` against the path tracer of `tools/reference`, and shows it. `room.blood` is a whole small game with a lamp and a window.

![A street at night with a thousand lamps](pictures/street.png)

![A room lit through its door](pictures/doorway.png)

## Commands

```sh
blood build --release light_check.main -o light.exe
./light.exe truth TRUTH cornell doorway mover columns street cells hall floor --frames 384   # minutes, once
./light.exe quality TRUTH            # every score, three to five minutes
./light.exe layers TRUTH OUT         # the same for the still pictures, and saves mine, truth and error side by side
./light.exe steady                   # flicker and trails
./light.exe leaks
./light.exe answer                   # frames until a lamp in the next room has lit this one, and until it has gone
./light.exe clouds TRUTH OUT         # how much patches of flat walls stand out, in steps of 255
./light.exe crawl TRUTH              # how such patches change in two seconds, for one who stands and one who walks
./light.exe edges                    # how straight the edges of the sun's shadows are
./light.exe cost street              # milliseconds of each pass at 2560 by 1440
./light.exe cost street 1            # the same behind a pane of glass that fills the view
./light.exe cost street walks        # the same for one who walks
./light.exe cost crowded             # the same with 4,096 lamps. `--rests off` keeps up the full work of a changing world
./light.exe arrival                  # what a model of 200,000 triangles costs when it arrives during play
./light.exe look SCENE TEXTURE FILE  # any texture of the frame, with every check on
```

Add `--tier medium` or `--tier low`, `--bounce points`, `--backend vulkan`, or `--only SCENE`.

`--backend vulkan` uses SDL Vulkan. `--backend native-vulkan` uses `engine/vulkan`,
refuses fallback and checks the actual driver. For example,
`./light.exe marks street --frames 90 --backend native-vulkan` prints each
picture's target hashes for comparison with a fresh process.

`truth` keeps its pictures in two folders for two seeds. Their distance is the noise beside each score.

## How bounced light is found, and why

Four ways were compared for an RTX 3090 at 2560 by 1440 without hardware ray tracing. The software tracer here casts one to two thousand million rays a second in these scenes.

| Way | On paper | Result |
|---|---|---|
| Points in the air that know light and sight (Majercik 2019) | 0.3 million rays a frame. Cheap, but light changes only every half metre | Built. It is the `low` tier |
| A ray for each half-size pixel, and the points where it lands | 0.9 million rays more. Sharp where things touch | Built, and chosen by the numbers below |
| Radiance cascades in 3D (Sannikov 2023) | Points every quarter metre over 32 metres need about 170 million short rays a frame | Ten times too slow here |
| Voxel cones | 256 voxels over 32 metres are 12 centimetres wide, so walls under 25 leak | Fails the test for leaks |

## Reading the numbers

- FLIP is 0 for equal pictures. Compare it with the noise beside it, because the tracer's own pictures differ by that much.
- `clouds` looks only at flat walls where the true light is smooth. A patch counts by how much it differs from the eight around it, more than the path tracer's does, after exposure and film. One step of 255 is what an eye just finds on a wide smooth wall. `unsure` is the part that the path tracer's own noise can make.
- `crawl` follows patches over the wall. For one who walks, each view is drawn once more from a standstill, and only what the two differ by counts.
- The last column of `crawl`, the change in 0.1 s, holds each patch against itself a moment before, also for one who walks. Until the end of 2026 it was held against a still picture as well, and on a rough floor two still pictures of one view differ by 6.5 steps, more than any walker sees change.
- `flicker` and `trails` compare a frame in motion with the same moment drawn from a standstill. `standing` has no motion at all, so it is the floor. Where a scene is noisy, `trails` says nothing: it reads above 0 for `standing` too.

## Baseline, 2026-12-30

RTX 3090 shared with other work, Direct3D 12. Vulkan gives the same means to four digits.

| | High | Medium | Low | Noise of the truth |
|---|---|---|---|---|
| Direct light, mean FLIP of 13 scenes | 0.073 | 0.072 | 0.077 | 0.034 |
| Bounced light, mean FLIP of 7 scenes | 0.091 | 0.088 | 0.182 | 0.058 |
| How open surfaces are, mean FLIP of 7 scenes | 0.123 | 0.135 | 0.204 | 0.016 |
| Whole picture, mean FLIP of 7 scenes | 0.103 | 0.100 | 0.165 | 0.047 |
| All light passes, `street` with 1,000 lamps, ms | 9.2 | 6.4 | 4.9 | |
| All light passes, `doorway`, ms | 6.2 | 4.2 | 3.1 | |
| A pane that fills the view, in `doorway`, `street` and `crowded`, ms | 0.8, 1.4, 2.1 | | | |
| Frames until the next room has 90 % of a new lamp's light, and until 90 % of it is gone | 15, 11 | 14, 11 | 11, 10 | |

The times and the frames of `medium` and `low` are from a quiet morning, before the last changes to shadows and corners and before the work on 4,096 lamps below, which made every scene with many lamps faster.

The scenes `tube` and `panel` are new since the evening of that day. The other scores are what they were without them.

Direct light, `high`, scene by scene. The noise is how far two runs of the path tracer are apart.

| Scene | FLIP | Noise | What is off |
|---|---|---|---|
| `doorway` | 0.007 | 0.004 | |
| `wires` | 0.022 | 0.022 | |
| `lamps` | 0.025 | 0.028 | |
| `fence` | 0.026 | 0.018 | |
| `relief` | 0.038 | 0.024 | |
| `mover` | 0.053 | 0.034 | |
| `tube` | 0.069 | 0.026 | The path tracer's tube is eight flat strips |
| `street` | 0.075 | 0.087 | |
| `dense` | 0.089 | 0.045 | |
| `cornell` | 0.091 | 0.017 | The narrow corner, and a rim that covers one hundredth of a pixel |
| `columns` | 0.112 | 0.019 | The column 20 centimetres from the lamp |
| `spheres` | 0.177 | 0.080 | The dark side of smooth metal, where both pictures look black |
| `panel` | 0.180 | 0.032 | The shadow of a block under a panel that is larger than the block |

In a still picture `medium` is as good as `high`. The difference is noise in hard lighting: a lamp 20 centimetres from a column leaves 13 % against 24 % off, and half the flicker.

| Of `high` | Value |
|---|---|
| `quality`, mean FLIP of all layers, with `tube` and `panel` | 0.097 |
| Edges of the sun's shadows, mean distance from a straight line | 0.08 pixels |
| Flicker under a moving lamp, and in a moving view | 0.0018, and 0.0116 |
| Trails under a moving lamp, as a share of the last frame | 0.053, and 0.12 in the lower tiers. It was 0.017, 0.17 and 0.23 before the points of the light field asked each other whether light is changing |
| Light through walls of 50 mm, and of 100 mm | 0.0001 %, and less than 0.0001 % |
| The same in the `low` tier | 0.43 %, and 0.18 % |
| `blood bench engine/light`: 1,000 lamps sorted, 1,000 instances in a tree | 0.17 ms, 1.8 ms |

## Light that bounces more than once

A ray from a pixel lands on a wall, and asks a point of the light field what light falls there. The point stands up to half a metre in front of the wall, where it is brighter: a room's walls are lit from inside, and the point is farther inside. In a closed room that made each bounce after the first about 7 % too bright.

So the point works out what falls on the wall behind it. Its own rays tell it how far away the wall is, and each ray counts as the wall would see what it met. The wall itself is left out, or it would light itself a little more with each bounce.

`engine/light/furnace_tests.blood` works this out on the processor for simple rooms, with the true light beside it:

| Room | One bounce through the field, before | After |
|---|---|---|
| Closed, a lamp in the middle | 1.06 | 1.01 |
| Closed, a tube | 1.06 | 1.01 |
| The box of Cornell | 1.10 | 1.05 |
| Thin columns, a lamp 35 centimetres from one | 1.25 | 1.23 |

| Mean FLIP | Before | After |
|---|---|---|
| Bounced light, 7 scenes | 0.116 | 0.091 |
| Whole picture, `high`, `medium`, `low` | 0.123, 0.121, 0.197 | 0.103, 0.100, 0.165 |

A part of this comes from `panel`. The path tracer's panels are black boards, and the scene now has such a board for the engine too.

What did not help: twice as many directions for each point, and rounding fairly where the running mean is stored. That one gives back light that 16-bit floats lose, and makes the whole picture 0.105.

## Glass

`render.Cover.Glass { clear: 0.9 }` multiplies what is behind it by its colour and adds what it mirrors. The same share holds for the light that passes it. Beside each shadow map lies a picture of half its side, drawn from where the light is: it starts white, and every pane multiplies it. Rays that bounce take the colour from the triangles of the pane.

The path tracer knows no glass, so the tests ask for exact shares instead:

| What | Expected | Within |
|---|---|---|
| A glowing board behind a green pane, with the layer and without | colour times `clear` times 0.96 | 2 % |
| A floor under a green pane, in the sun and under a lamp | the same | 2 % |
| What lies before the pane, and the floor beside it | unchanged | 2 % |
| A room whose only light comes through a green pane | the same | 8 %, because some light goes back and forth |
| The same rooms with the sun and with the sky alone | the same | 8 % |
| A lamp under a glass shade, and a single sheet from both sides, on the floor and in what bounces | the same, and no colour from behind a sheet with one side | 2 % and 8 % |
| A white ball of glass with two sides before a white sky | cannot be seen | 1 %, and up to a fifth darker with the layer |
| A pane that has faded away by the colour of its instance | no colour anywhere | 1 % |
| A pane that lets nothing through, against a solid one | the same light | 5 % |

A pane that fills the view at 2560 by 1440 takes 0.8 ms in `doorway`, 1.4 ms in `street` and 2.1 ms in `crowded`. Once a game has glass, direct light in `crowded` takes 3.5 ms and no longer 2.9. A game without glass pays nothing.

## More lamps than shadow maps

58 lamps have shadow maps, and in the lower tiers 42 and 28. The others once shone through all walls. Now a ray for each half-size pixel asks for one of them, and what is added up and smoothed is only the share of their light that arrives. The light itself is worked out for each pixel as before.

Direct light, mean FLIP without the rays and with them. The noise is how far two runs of the path tracer are apart:

| Scene | High | Medium | Low | Noise |
|---|---|---|---|---|
| `cells`: 49 small rooms with 192 lamps, seen from the one without | 0.607, 0.123 | 0.714, 0.098 | 0.741, 0.105 | 0.092 |
| `hall`: 120 candles on tables, and nothing between them | 0.219, 0.088 | 0.271, 0.085 | 0.389, 0.083 | 0.040 |
| `street`: 1,000 lamps, most of them small bulbs | 0.075, 0.063 | 0.077, 0.065 | 0.081, 0.069 | 0.087 |
| `lamps`: 96 lamps over a floor with a few pillars | 0.025, 0.021 | 0.030, 0.022 | 0.036, 0.025 | 0.028 |

A player sees it in houses, caves and ships with many lit rooms, and in halls with many small lamps. In a street at night one has to look for it.

What it costs at 2560 by 1440, in ms, without the rays and with them. Each value is one run in which nothing else used the card:

| | `crowded`, whole frame | `cells`, whole frame | The passes for the rays |
|---|---|---|---|
| High | 9.2, 10.4 | 19.9, 21.6 | 1.7, 2.4 |
| Medium | 7.4, 8.5 | 14.0, 16.4 | 1.4, 1.6 |
| Low | 6.2, 7.4 | 11.2, 12.6 | 1.3, 1.4 |

The passes for the rays took 0.2 to 0.7 ms less before highlights got a share of their own. The whole frame did not grow by as much: it is 0.5 ms shorter in `cells` in `high`, the same in `crowded`, and 0.2 to 0.3 longer in the lower tiers.

- **What rays remember has to fit.** A bright cellar under a dark room takes nearly all rays, if lamps are drawn by their brightness alone. So small cells of the world note which lamps were reached from there, and most rays go to those.
- **A lamp that loses its map** keeps its shadow. In a room under which seventy brighter lamps go on, the upper half of the picture stays within 8 % on average in every frame. Without rays the room becomes 17 times too bright.
- **A lamp looks the same with a map and without one.** The same lamp hangs in a room twice, once alone and once with seventy strong ones below the floor that take all maps. The table says which part of its light is there without a map, and how far 95 and 99 of 100 places are off at most, in steps of 255:

  | Lamp | High, before | High | Medium | Low |
  |---|---|---|---|---|
  | Point | 0.97, 9.1, 57 | 0.98, 2.3, 7.1 | 0.97, 2.7, 7.3 | 0.97, 3.6, 14.5 |
  | Ball | 0.97, 9.2, 59 | 0.97, 2.4, 8.0 | 0.97, 2.9, 9.0 | 0.97, 3.6, 15.0 |
  | Tube | 0.55, 19.1, 71 | 0.92, 2.3, 7.4 | 0.91, 2.6, 9.2 | 0.91, 3.2, 15.1 |
  | Panel | 0.62, 22.7, 36 | 1.00, 1.4, 5.7 | 1.00, 1.5, 5.5 | 1.01, 1.8, 10.8 |

  Three things were wrong. Half of a panel below a ceiling was asked for inside the ceiling. A lamp behind a wall was still mirrored by a smooth floor, because the share of the dull light was used for the highlight as well. And rays took a long tube for a point, so that lamps behind walls seemed to matter more beside its ends. Now the rays and the picture ask the same function, `lamp_light`, how strong a lamp is.
- **A cell of the world remembers eight lamps.** For a while it was only four, because all names were odd. Eight frames after a cut a room with eight lamps was 3.5 % off with eight places and 4.4 % with four, and in `low` 5.4 and 8.7 %. Those are historical measurements. Every pixel now reads the same previous-picture table. Visible rays merge into a separate next table by atomic maximum; the tables swap after all ray pieces finish. Importance, age and a stable lamp name choose the winner, and hints not refreshed expire after fifteen active ray pictures. This removes the scheduling-dependent writes that made repeated street shadows differ. [Exact-repeat checks and current quality evidence](../../docs/design/research/street-determinism.md).
- **A lamp ends at the horizon of the surface.** The side of a crate below a tube may cut through the tube, and only the part in front of that side lights it. The light was cut off there, but rays still asked for all of the tube, and those to the part behind ended in the crate. So what was cut off counted twice: the side had 56 to 82 % of its light, and now it has 98 to 100.
- **While the camera stands, no ray is cast.** So rays go on for 24 frames after a stop, or what came into view last would keep its stains. Antialiasing shifts each frame a little, and along an edge a pixel is the wall in one frame and the sky in the next. It takes what its neighbours on the wall know.
- **Wires, railings and poles** of a pixel or less have few half-size pixels, and those show them in some frames only. Four things keep them right:
  - Every row and every column of the picture has half-size pixels. Before, two rows of four had none, and a level wire there got the full light of all hidden lamps.
  - A pixel that shows the sky keeps what it knows of the wire until the wire is back.
  - One that knows nothing takes what its neighbours know, on whatever surface, and nothing at all is dark. Full light would shine out.
  - While the work rests a guess has to last. A wire half a pixel thick shows its front in one frame and its lower side in the next. The second wiped out what was known of the first, and wires that a lamp did light went down to a fifth of their light as soon as everything stood still.

  In the light of hidden lamps they have 0.0 now, where they had 4 to 25, and in the light of a lamp that does reach them 0.8 to 1.3 of what they have with a shadow map.
- **Lamps that a pass adds on the graphics card** come and go without a word, so nothing rests while a frame has such a pass. Nor does it before the last lamp has its shadow map, which in `low` can be 27 frames after the eye has jumped.
- **A lamp that moves without a map** is 4 % off at 2 metres a second and 8 % at 7, against the picture after a standstill. A block that moves in its light is 2.5 % off. When nothing moves it is 1.3 %.
- **Walls waver while one walks** when lamps change their shadow maps, as they do in `cells` with each step. What is remembered was first corrected by a hint that differs from place to place. Now it goes by the sums of the lamps, which are exact, and wavers half as much.
- **Fewer maps would do.** With the 18 large maps alone and rays for all others, `cells` was at 0.108, `hall` at 0.067, and direct light in `cells` took 7.3 ms and not 11.9. That has to wait until rays know leaves and models that bend.

## Walls without stains

A mean over a picture says little about a wall with faint clouds on it, and an eye sees them at once. So `clouds` measures them, and `crawl` whether they move. Three suspects were turned off one at a time:

| Suspect | Share in the stains of `hall`, `low` |
|---|---|
| Rays that end in one cell of the world share three lamps, drawn for the whole cell and not for their own place | More than half: 12.0 steps become 4.0 |
| Few rays find a small bright place, such as a lit doorway | The rest. In `doorway` and `cornell` it is all of it |
| Limits on bright samples | Nothing |

What helps now:

- **Each ray chooses its lamp for its own place**, from seven that its cell offers. Beside a candle the light is a hundred times stronger than on average in the cell, and a lamp drawn for the cell was that much too bright there.
- **Points of the light field remember 64 frames** and no longer about 11. The eye gets this slow mean. It may differ from the quick one only by three times the noise that the quick one has shown, so it cannot hold on to light that is gone. Light that bounces on goes by the quick one, or each bounce would lag behind the one before.
- **`medium` keeps samples as `high` does**, one for four half-size pixels.
- **Means are rounded fairly.** A step of a mean over 64 frames is smaller than a 16-bit float can tell. Cut off each time, it made closed rooms darker.
- **The noise is judged by the brighter of the two means.** A point that gets its light from a small window misses it in most frames. The quick mean then falls, and took the slow one along, which never came up again. In `low` a dark hall had 0.66 of the light that `high` finds, and now it has 0.89.
- **The finest grid begins half a metre lower**, so that a floor lies in it for an eye at 1.5 to 2 metres. In `low` the black spots below and behind things on the floor of `cells` are gone: 2,285 pixels, and now none. In `hall` 47 of 211 are left.

The table says how much 99 of 100 patches of 16 pixels stand out at most, in steps of 255, 150 frames after a cut: before, and now. The pictures are 960 by 640. Patches of 32 pixels are in brackets. Each number is one run, and chance moves it: `hall` in `low` gave 1.2 and 1.5.

| Scene | High | Medium | Low |
|---|---|---|---|
| `cells` | 0.8, 0.8 (0.5, 0.5) | 0.9, 0.7 (1.2, 0.7) | 1.0, 1.0 (1.3, 0.9) |
| `hall` | 1.0, 0.9 (1.0, 0.8) | 1.3, 0.9 (1.8, 0.9) | 3.2, 1.2 (3.3, 2.0) |
| `doorway` | 1.0, 0.9 (1.1, 1.0) | 1.4, 1.1 (1.9, 1.3) | 1.8, 1.6 (2.7, 2.2) |
| `cornell` | 0.9, 0.9 (0.5, 0.6) | 0.8, 1.0 (0.5, 0.6) | 2.0, 1.8 (1.2, 1.1) |
| `street` | 1.3, 1.3 (1.1, 1.0) | 2.1, 1.3 (3.3, 0.9) | 1.5, 1.3 (1.3, 0.9) |
| `columns` | 0.8, 0.8 (0.5, 0.5) | 0.8, 0.8 (0.5, 0.4) | 1.0, 0.8 (0.7, 0.6) |
| `panel` | 1.2, 1.1 (0.5, 0.6) | 1.4, 1.5 (0.6, 0.6) | 1.5, 1.5 (0.9, 0.8) |
| `tube` | 0.4, 0.4 (0.7, 0.6) | 0.4, 0.4 (0.6, 0.7) | 0.5, 0.5 (0.9, 0.9) |

How much such a patch changes within two seconds, its largest value less its smallest, for 99 of 100 patches at most, before and now:

| Scene | High | Medium | Low |
|---|---|---|---|
| `cells`, standing | 0.2, 0.2 | 1.3, 0.3 | 2.1, 0.2 |
| `cells`, walking | 1.1, 0.6 | 2.7, 0.9 | 2.0, 1.1 |
| `hall`, standing | 0.6, 0.2 | 2.7, 0.5 | 8.6, 1.3 |
| `hall`, walking | 1.8, 0.6 | 3.6, 1.5 | 10.0, 4.6 |
| `doorway`, standing | 0.4, 0.4 | 3.3, 1.3 | 5.9, 1.1 |
| `doorway`, walking | 1.1, 1.1 | 6.4, 1.9 | 3.8, 1.6 |
| `street`, standing | 1.0, 0.5 | 1.6, 0.4 | 1.9, 0.7 |
| `street`, walking | 2.3, 0.7 | 2.0, 1.1 | 3.4, 1.9 |

For one who walks, the measure has a floor, because two pictures from a standstill differ as well: 0.4 to 1.6 steps in `high`, 0.7 to 2.7 in the lower tiers. Most of the numbers above are no higher. In `cells` only 11 patches stay in view for so long.

Bounced light is as true as before: a mean FLIP of 0.096 over all layers and scenes in `high` where it was 0.098, 0.100 for 0.099 in `medium`, and 0.151 for 0.157 in `low`. All of it costs 0.2 to 0.4 ms at 2560 by 1440 in `high`, 0.4 to 0.5 in `medium` and 0.15 in `low`.

A long memory must not leave trails. So points ask each other whether light is changing. Each has eight rays that never change their way, and they miss a door easily, but a neighbour's do not. A lamp in the next room now has nine tenths of its effect after 11 to 25 frames, and is gone after 10 to 12. Without the neighbours it was 44 and 29. When the light around a point falls below a tenth, after a flash, what is stored falls with it.

What did not help, or not enough:

- Turning the rays of each point by themselves. Points then err each in its own way, and the walls show it more.
- Lifting a lamp off the surface by the width of a ray. That takes nearly all noise away, but light that belongs on a narrow table falls beside it: bounced light in `hall` went from 0.10 to 0.42 in FLIP.
- A slow mean that also feeds the next bounce. A lamp that went out in the next room then left 6 % of its light after 50 frames, and not 1 %.
- Starting the points that come in while one walks with what the next grid knows. No number got better.
- Storing at most 2,000 times the light of white paper. The ground in the sun outside is brighter than that for the exposure of a room, and the room behind the door went dark.

What is left in `street` and `panel` lies beside the edges of shadows on the ground and not on walls.

## Rough floors before bright doors

At a flat angle even dull boards mirror what is bright: most of what one sees of a floor before a door is the door. For that the engine once asked the light field, which knows light from all around but not where it is. So the floor stayed dark. Now the samples that the rays of bounced light have found are drawn a second time, by what they bring to the highlight. It costs one more ray for a pixel that takes a neighbour's sample, and no new samples.

Scene `floor`, part of the traced light (8,192 paths a pixel), before and now:

| Place | Before | High | Medium |
|---|---|---|---|
| The glow on the near floor | 20 % | 84 % | 83 % |
| The floor before the door | 21 % | 84 % | 88 % |
| The floor beneath the table | 67 % | 86 % | 90 % |
| The table top | 73 % | 99 % | 94 % |
| Side of a box of rough metal | 252 % | 98 % | 89 % |
| A kettle of rough metal | 105 % | 106 % | 114 % |

Over all scenes the mean FLIP of the whole picture goes from 0.100 to 0.089 in `high` and from 0.101 to 0.090 in `medium`. Most of it is the wet road in `street`: 0.154 to 0.103. `low` casts no such rays and stays as it is.

- **What is remembered belongs to where the eye was.** A mean over a second is right for dull light, which looks the same from everywhere. A highlight changes with each step, and in the middle of the floor a walker saw 27 % too much, in the picture even 62. So every pixel says in each frame how much brighter its sample is from here than from where the eye was a frame ago, and what is remembered is multiplied with that. Now the walker is 2 to 3 % off.
  - Pixels that wait for their turn have to say it too. While nothing else changes only two in five cast a ray, and with those alone half of the error stayed.
  - The neighbours are summed before the division. A ratio for each pixel speaks for the dark walls, because most samples are walls. A difference for each pixel is right on average and far too noisy.
- **The blur is as wide as the way to the mirrored thing allows.** A rough surface blurs a door four metres away over half a metre, and the leg of a table that stands on it not at all. Eight looks over a disc of that size, four times, are calmer than six runs of sixteen looks each, and take 0.43 ms and not 0.9.
- **While the eye stands the memory is four times as long.** Then nothing can drag behind. Two things keep it from holding on to light that is gone:
  - Where the light field says that light changes, it is as short as that of dull light.
  - Light that fades slowly gives no such sign. There the quick mean of the dull light all around differs from the slow one, and what is remembered of the highlight then follows the dull light down. Two frames of a lamp with 1e38 candela left 1.24 times the room's own light after ten seconds, and now 0.18. Following it everywhere brought the noise of the dull light along, and a floor in `medium` wavered by a third more.
- **What is missing:** what a rough surface mirrors *on*. Where a ray lands, every surface counts as dull. The far side of the box gets most of its light by way of the floor, and has 38 % of it. With a dull floor it has 102.

In `crowded` at 2560 by 1440 all of it takes 0.9 ms in `high` and 0.7 in `medium`, for one who stands and one who walks. It needs 22 and 24 MB there. The floor changes by 0.7 steps of 255 in 0.1 s for a walker, and by 1.4 without all this.

## What a game can do to it

What is kept from frame to frame is tested with what games do by accident, in `light_check_tests.blood` and `engine/light/state_tests.blood`:

- **A number that is none** (NaN or infinite) in any field of a scene, for two frames. A lamp with one lights nothing, and `Renderer.problems()` says why. Two seconds later the room looks as if nothing had been. Light without end needs longer: less than a fifth of the room's light is left after ten seconds.
- **A flash.** A lamp two hundred times as strong as all others together, for two frames, leaves a tenth of the room's light after a third of a second. One of ten times leaves nothing that can be measured.
- **Black frames**, one or five, and **a sun that jumps**.
- **Eight hours.** The ways of the rays came from the number of the frame times a fraction, in a 32-bit float. After a day it knew only eight ways. Now it is reckoned in whole numbers.
- **Sixty sizes and two renderers in turns** on a card with 1 GB.
- **The edge of the picture.** The last row of a floor was a seventh too dark: the normal of a surface was taken from a pixel below the picture. With an odd height the last half-size pixel also stood for a row that is not there.

## 4,096 lamps

Scene `crowded`, `high`, 2560 by 1440, Direct3D 12, medians of runs in which nothing else drew. On average 24 lamps reach a pixel.

| Step | All light passes, ms | Direct light, ms |
|---|---|---|
| Before | 15.2 | 7.1 |
| Lists for surfaces alone. A pixel looks at 29 lamps and no longer at 145 | 12.3 | 4.8 |
| A shadow whose first 4 samples agree is done. Tiles sort out lamps in groups of 64 | 8.4 | 2.75 |
| Rays of the light field and of `light around` share their ways | 7.7 | 2.7 |
| While nothing changes, the work is done in turns | 5.9 | 2.75 |

While the world changes the passes take 7.8 ms. Steps 1 and 3 gave the same pictures to the last bit. Step 2 is 0.0007 away in FLIP, and the picture at rest 0.0197. Two pictures 200 frames apart differ by 0.0212 without any of this.

What is left is the light itself: 24 lamps on each of 3.7 million pixels are 88 million shadings a frame.

The outlines of balls, tubes and panels once stood in arrays, for the part of them below the horizon to be cut off. Those arrays slowed the shader down for points as well. Now the cut is worked out edge by edge, with the same result. Direct light in `cells` takes 10.6 ms and not 11.5, and in `crowded` 2.9 and not 3.05.

## A model that arrives during play

199,808 triangles arrive in frame 60. Times are of the processor, the lowest of three runs for each frame, because other programs kept it busy.

| Milliseconds | Without the layer | With it |
|---|---|---|
| A frame before | 0.2 | 0.7 |
| A frame while the tree grows, median | 0.2 | 1.6 |
| The frame in which it arrives | 4.2 | 6.7 |

The layer turns about 1,000 triangles a frame into trees. A tree over 20,000 at once takes 41 ms.

## What still looks wrong

- Smooth surfaces do not show what glows near them: the road in `street` should mirror the shop windows.
- The shadow in the narrow corner behind the tall block of `cornell` is too light, and the floor there has faint stripes.
- Bounced light is not exact. Mean light over the true one: `panel` 1.00, `mover` 1.01, `tube` 1.02, `columns` 1.03, `cornell` 1.04, `doorway` 1.06, and `street` 0.92. See the next chapter.
- The shadow under a panel that is larger than what throws it is too dark, because its map is drawn from the panel's middle.
- `openness` differs most where something thin stands before a far wall.
- At the foot of a wall that stands right above a strong lamp, that lamp's shadow map lets a bright line through, one pixel wide.
- Edges of boxes show a faint light line, one pixel wide and about 15 of 255 brighter.
- With a lamp very near a surface, bounced light shows soft blotches that move slowly.
- A camera that moves through a still world sees a little more noise in bounced light than before the work was done in turns: 12 % off, and 11 % then. A frame drawn from a standstill is 11 % off.
