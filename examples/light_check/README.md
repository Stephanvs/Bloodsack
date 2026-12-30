# light_check

Measures `engine/light` against the path tracer of `tools/reference`, and shows it. `room.blood` is a whole small game with a lamp and a window.

![A street at night with a thousand lamps](pictures/street.png)

![A room lit through its door](pictures/doorway.png)

## Commands

```sh
blood build --release light_check.main -o light.exe
./light.exe truth TRUTH cornell doorway mover columns street --frames 384   # minutes, once
./light.exe quality TRUTH            # every score, one to two minutes
./light.exe layers TRUTH OUT         # the same for the still pictures, and saves mine, truth and error side by side
./light.exe steady                   # flicker and trails
./light.exe leaks
./light.exe answer                   # frames until a lamp in the next room has lit this one
./light.exe edges                    # how straight the edges of the sun's shadows are
./light.exe cost street              # milliseconds of each pass at 2560 by 1440
./light.exe cost crowded             # the same with 4,096 lamps. `--rests off` keeps up the full work of a changing world
./light.exe arrival                  # what a model of 200,000 triangles costs when it arrives during play
./light.exe look SCENE TEXTURE FILE  # any texture of the frame, with every check on
```

Add `--tier medium` or `--tier low`, `--bounce points`, `--backend vulkan`, or `--only SCENE`.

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
- `flicker` and `trails` compare a frame in motion with the same moment drawn from a standstill. `standing` has no motion at all, so it is the floor. Where a scene is noisy, `trails` says nothing: it reads above 0 for `standing` too.

## Baseline, 2026-12-30

RTX 3090 shared with other work, Direct3D 12. Vulkan gives the same means to four digits.

| | High | Medium | Low | Noise of the truth |
|---|---|---|---|---|
| Direct light, mean FLIP of 13 scenes | 0.074 | 0.074 | 0.079 | 0.034 |
| Bounced light, mean FLIP of 7 scenes | 0.116 | 0.115 | 0.236 | 0.058 |
| How open surfaces are, mean FLIP of 7 scenes | 0.123 | 0.135 | 0.204 | 0.016 |
| Whole picture, mean FLIP of 7 scenes | 0.123 | 0.121 | 0.197 | 0.047 |
| All light passes, `street` with 1,000 lamps, ms | 9.2 | 6.4 | 4.9 | |
| All light passes, `doorway`, ms | 6.2 | 4.2 | 3.1 | |
| Frames until the next room has 90 % of a new lamp's light | 28 | 22 | 28 | |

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
| `quality`, mean FLIP of all layers, with `tube` and `panel` | 0.109 |
| Edges of the sun's shadows, mean distance from a straight line | 0.08 pixels |
| Flicker under a moving lamp, and in a moving view against a standing one | 0.0021, and 0.0148 against 0.0153 |
| Trails under a moving lamp | 0.0001 |
| Light through walls of 50 mm, and of 100 mm | 0.0001 %, and less than 0.0001 % |
| The same in the `low` tier | 0.34 %, and 0.14 % |
| `blood bench engine/light`: 1,000 lamps sorted, 1,000 instances in a tree | 0.17 ms, 1.8 ms |

## 4,096 lamps

Scene `crowded`, `high`, 2560 by 1440, Direct3D 12, medians of runs in which nothing else drew. On average 24 lamps reach a pixel.

| Step | All light passes, ms | Direct light, ms |
|---|---|---|
| Before | 15.2 | 7.1 |
| Lists for surfaces alone. A pixel looks at 29 lamps and no longer at 145 | 12.3 | 4.8 |
| A shadow whose first 4 samples agree is done. Tiles sort out lamps in groups of 64 | 8.4 | 2.75 |
| Rays of the light field and of `light around` share their ways | 7.7 | 2.7 |
| While nothing changes, the work is done in turns | 5.9 | 2.75 |

While the world changes the passes take 7.6 ms. Steps 1 and 3 gave the same pictures to the last bit. Step 2 is 0.0007 away in FLIP, and the picture at rest 0.0197. Two pictures 200 frames apart differ by 0.0212 without any of this.

What is left is the light itself: 24 lamps on each of 3.7 million pixels are 88 million shadings a frame.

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
- Light that has bounced more than once is too bright. Mean light over the true one: `mover` 1.01, `columns` 1.02, `cornell` 1.04, `tube` 1.06, `doorway` 1.10, `panel` 1.22, and `street` 0.89. The first bounce alone is right: `panel` 0.99, `tube` 1.01, `cornell` 1.02. With exactly two, the second is 1.27, 1.09 and 1.09 times the true one. It does not go away with more directions in the light field.
- The shadow under a panel that is larger than what throws it is too dark, because its map is drawn from the panel's middle.
- `openness` differs most where something thin stands before a far wall.
- Edges of boxes show a faint light line, one pixel wide and about 15 of 255 brighter.
- With a lamp very near a surface, bounced light shows soft blotches that move slowly.
- A camera that moves through a still world sees a little more noise in bounced light than before the work was done in turns: 14 % off, and 11 % then. A frame drawn from a standstill is 13 % off.
