# Lamps in flat games

A small tiled room, a carpet, a table and a hero beside the door into a dark corridor. One wall lamp lights the room.

Without a bounce:

![The furnished room without bounce](pictures/bounce_house_without.png)

With `scene.bounce2 = true`, at the same exposure and with the same lamp:

![The furnished room with bounce](pictures/bounce_house_with.png)

The orange wall reflects warm light into the shadow beside the table and through the door. `scene.reflects2` is the share that
surfaces reflect: 0.6 by default, 1.0 for more, 0.3 for less. It scales that same reflection and adds no source of its own.
`blood run light2_check.main -- bounce-house FOLDER` saves the pair. [`bounce_house.blood`](bounce_house.blood) is the scene.

## A cave in pixel art

A cave in pixel art, 320 by 180 pixels shown four times as large. The hero holds a torch, and each mushroom has a small lamp.

![The cave](pictures/cave.png)

The same cave in a window that two players share. The torch stands outside of the right part and still shines into it.

![The cave for two](pictures/cave_for_two.png)

| Command | Does |
|---|---|
| `blood run light2_check.main -- cave FOLDER` | saves the cave by day, with its lamps, and six times as large |
| `blood run light2_check.main -- two FOLDER` | saves the cave for two |
| `blood run light2_check.main -- alike FOLDER` | saves the cave as `engine/shot` draws it, without a graphics card |
| `blood run light2_check.main -- posts FOLDER` | saves posts and walls around a lamp |
| `blood run light2_check.main -- thin FOLDER` | saves a lamp inside of a ball, and one that touches a thin wall |
| `blood run light2_check.main -- scroll FOLDER` | saves a torch on a wall in eight pictures of a camera that scrolls by quarters of a pixel. All eight have to look alike |
| `blood run light2_check.main -- costs` | prints the time of each pass |
| `blood run light2_check.main -- errors` | prints how far soft shadows are from exact ones |

[`cave.blood`](cave.blood) is the scene, and shows all that a game writes. [`judge.blood`](judge.blood) works out the exact shadows. What the package does and does not do is in the comment of [`engine/light2`](../../engine/light2/package.blood).

## The five sprite paints

Plain, Flash, Outline, Dissolve, Wave, and two rows of Palette, from left to right. Widths count pixels of the art. The outline fits
beside the part in its sheet, and the wave moves whole rows by whole pixels in pixel art.

![Paints on the graphics card](pictures/paints_pixels.png)

The same picture from `engine/shot`, without a graphics card:

![Paints on the processor](pictures/paints_pixels_by_hand.png)

In the dark the ink of the flash, outline and dissolving edge stays visible. Dissolved pieces cast no shadow.

![Paints in the dark](pictures/paints_dark.png)

`blood run light2_check.main -- paints FOLDER` saves these, a smooth version, and each picture drawn by the processor. At 1280 by
240, no pixel of the pixel-art pair differs by more than 4 of 255. The smooth pair has 4 such pixels, and the dark pair 128, of
307,200. None of the three has a difference above 40. Tests also compare turned, mirrored and reduced sprites on Direct3D 12 and Vulkan.

The solid-edge sheet and whole-pixel wave regressions both fail when their shader repairs are removed. The fractional mask test
fails without coverage of the edge, and the CPU mask is independent of the colour of the dissolving edge. Inspection can clear a
paint, names the choices whose values it cannot edit, and follows a paint that appears or disappears in a dump.

`blood run light2_check.main -- paint-costs` measures 10,000 visible sprites at 1920 by 1080. Milliseconds on the workstation's
RTX 3090, compared with base `ef1ed50cd1a7b4887757f1ad8031dcdeaac70bffb2dff39d791804300e699cc1`:

| Backend | Plain before: CPU / GPU | Plain now: CPU / GPU | All Flash: CPU / GPU |
|---|---|---|---|
| Direct3D 12 | 0.480 / 0.0249 | 0.545 / 0.0255 | 0.685 / 0.0346 |
| Vulkan | 0.494 / 0.0247 | 0.513 / 0.0253 | 0.656 / 0.0357 |

The order was base, current, current, base, with five warmed samples of each kind per process. Plain and Flash alternate within
each current process. The base has plain sprites in both positions, so its median has 20 samples and each current kind 10. Each
sample uses `Renderer.measure` with 32 repeats: the median of five pairs of command lists, with and without the repeats. CPU is
gathering plus recording; GPU is the `(all)` row. The timing queue held the card throughout. These small GPU differences are below
0.001 ms; the plain CPU difference of 0.02 to 0.07 ms per 10,000 sprites remains measurable in this run. No claim of zero CPU cost is made.

## One diffuse bounce

In `draw`, `cx.scene.bounce2 = true` lets a lamp's light reflect once from surfaces with `casts: true`.
The upper wall is orange, the floor's edge blue. There is one lamp in the left room. The lower corner of the right room sees
the lit orange wall through the doorway, and gets warm light without an extra lamp.

Without bounce, at 1920 by 1080:

![Direct lamps alone](pictures/bounce_without.png)

With one diffuse bounce, at the same exposure:

![One diffuse bounce](pictures/bounce_with.png)

The independent reference for the bounce alone, shown three times brighter:

![Geometric reference](pictures/bounce_reference.png)

The GPU's bounce at the same sample places and brightness:

![GPU indirect light](pictures/bounce_field.png)

The reference uses analytic f64 ray-box intersections and adaptive three-point Gauss angular integration. It splits angles at
every geometry corner and lamp-shadow boundary, rather than tracing the renderer's cells. The point lamp's first reflection
from an opaque surface is 0.6 times its linear colour times direct illumination. Tests hold the integrator to a closed-form white-wall
integral within 1e-9, verify convergence from tolerance 1e-7 to 1e-10, and seal the door to obtain zero first bounce in the right room.
The reference's coloured walls and floor are the same geometry as the game, with a zero-radius lamp for exact visibility.

At 258 air probes, both D3D12 and Vulkan have RGB RMS error **0.00448603** and maximum channel error **0.0222062**.
The denser reference has **13,656 probes**, RGB RMS **0.00365019**, maximum **0.0225886**, and relative RMS **8.98%**
of reference RMS brightness. These probes are in the room's air, at least 0.3 m from the partition and 1.5 m from the lamp;
`judge_bounce.py` specifies their selection. The GPU field is sampled from a 1920 by 1080 light map, with direct light subtracted.
1 is the engine's full daylight, and these errors are in linear light, before display encoding.

Error on the denser grid; orange is 0.02 absolute channel error, and grey places were not judged:

![Absolute error](pictures/bounce_error.png)

The cascades' columns and parity belong to world coordinates. Tests cross whole 0.25 m grid cells and move the camera by
quarter pixels at 1920 by 1080. Across five world probes, the largest camera-only change is **0.0001618**. With the lamp moving
too, the largest frame-to-frame change in error against the geometric reference is **0.0003404**. Both backends give the same
numbers. No history or random samples are involved. A sealed partition gives exactly zero added light at 90 probes; a scene
without casting reflectors gives byte-identical complete pictures with the option on and off. Split views match separate cameras
within one display level, also across two successive GPU devices.

### Why holographic cascades

Before integrating the renderer, two scalar CPU models were compared on three scenes: a doorway and a broad source, a small
circular source behind a post, and two offset walls. Deterministic tracing of 64 directions through the cells was compared with
holographic radiance cascades. The reference integrated 4,096 directions through the same piecewise-constant cells at selected
air probes. There was one warm run, then three timed runs per scene and method; the median is reported. These are CPU model
times, not the finished GPU renderer's times.

| Cells per side | 64-direction tracing, ms | Holographic cascades, ms |
|---|---|---|
| 64 | 52.57 to 70.58 | 2.51 to 2.68 |
| 128 | 369.96 to 498.92 | 10.72 to 10.95 |

Across those scenes HRC had RMS error 0.0020 to 0.0113, versus 0.0044 to 0.0060 for tracing. HRC's worst local error near the
small circular source was about 0.10. That limit matters less for broad, dim reflected surfaces: small direct lamps retain their
existing renderer. HRC was chosen for that large speed advantage. Only lit surfaces become its sources; a lamp itself is never
added to the field.

The method is written from Freeman, Sannikov and Margel, [Holographic Radiance Cascades for 2D Global Illumination](https://arxiv.org/abs/2505.02041),
2025, especially equations 14 to 21 and the cross filter. The interval composition comes from Sannikov,
[Radiance Cascades](https://github.com/Raikiri/RadianceCascadesPaper), 2023. Short rays use cell traversal as in Amanatides and Woo,
*A Fast Voxel Traversal Algorithm for Ray Tracing*, 1987. No third-party implementation was copied.

### Measured cost

RTX 3090, 1920 by 1080, the six-wall room with one lamp. The final choice is a grid of 256 by 256 cells.
Measured source: `8239de784096080742b933b0446592b405ba245c5c2dd33406de2fb759e8ca78`, on main base
`f3a80f677dc07662f6ad38e0edde003b428e5fffe9ea2a08c43bec994d258a80`.

| Backend | Direct only, GPU ms | With bounce, GPU ms | Added GPU ms | CPU command recording, off / on, ms |
|---|---|---|---|---|
| Direct3D 12 | 0.296 | 1.068 | 0.772 | 0.175 / 0.636 |
| Vulkan | 0.313 | 1.024 | 0.711 | 0.176 / 0.549 |

There were two processes per backend, in order D3D12, Vulkan, Vulkan, D3D12. Each warmed both modes, then took five samples
of each, alternating which went first. The table is the median of ten samples per kind. Each GPU sample is 16 complete frames
in one command list, with an empty-list time subtracted, through `Renderer.measure_frame`. The timing queue held the graphics
card throughout. CPU recording is the median of the two processes' `(all)` rows from `Renderer.measure`, each itself the median
of five pairs of lists, with and without repeats. Scene gathering and graph allocation are outside that CPU column.

A separate run compared a lamp game that **never enables bounce** with the same main base before this feature. Only the identical
scene and timing harness were added to that baseline. For each backend, processes ran in order baseline, current, current, baseline;
each produced ten warmed direct-only samples of 16 frames. No bounce kit was warmed or kept in the current run.

| Backend | Before feature, GPU ms | Feature present, never enabled, GPU ms | CPU recording, before / present, ms |
|---|---|---|---|
| Direct3D 12 | 0.321 | 0.324 | 0.199 / 0.167 |
| Vulkan | 0.314 | 0.314 | 0.235 / 0.237 |

It adds **zero passes, zero textures and zero buffers** in this case. The GPU differences are 0.0035 ms and 0.0005 ms, within
sample variation; there is no measurable disabled-path regression. D3D12 baseline samples ranged from 0.291 to 0.452 ms,
and current samples from 0.321 to 0.350; Vulkan ranges were 0.301 to 0.425 and 0.308 to 0.402. No claim is made that wall-clock
measurements are exactly equal.

Before choosing the smaller grid, two processes of each candidate were measured in order: pre-bounce main, 512 cells,
256 cells, 256 cells, 512 cells, pre-bounce main, for D3D12 and then Vulkan. That earlier baseline was
`11d485bc5eb7efa8f3fc172d5d50743c017b156ea70c1fcdddb3ff86c07da343`. At 512 cells, total frame time was 2.884 ms on D3D12
and 2.510 ms on Vulkan; at 256 cells, it was 1.084 and 1.024 ms. Each is a median of ten warmed, alternating samples.

Almost all added GPU time is in `flat bounce`: lighting the surfaces and the four quadrants of cascade tracing, extension, merging
and filtering. In the 512-cell candidate this pass took about 2.4 ms on D3D12 and 2.1 ms on Vulkan; reflector capture was below
0.005 ms. At 256 cells the pass took about 0.74 and 0.70 ms. The transport's area is one quarter, and it has one fewer level.
The smaller grid was chosen: dense-reference RMS rises from 0.00220 (5.42% relative) to 0.00365 (8.98%), while maximum error
changes from 0.0208 to 0.0226. The motion and sealed-door tests still hold. The feature remains off by default.

### Run the proof

| Command | Does |
|---|---|
| `blood run light2_check.main -- bounce-house FOLDER` | saves the furnished game room/corridor pair |
| `blood run light2_check.main -- bounce FOLDER` | saves the full-size before/after game pictures |
| `blood run light2_check.main -- bounce-reference FOLDER` | computes the slow 192 by 108 reference and raw RGB JSON; no GPU |
| `blood run light2_check.main -- bounce-field FOLDER` | exports the GPU's bounce at those same sample places |
| `python examples/light2_check/judge_bounce.py FOLDER` | reports dense-grid error and writes its picture |
| `blood run light2_check.main -- bounce-costs-d3d` | repeated 1920 by 1080 D3D12 timing |
| `blood run light2_check.main -- bounce-costs-vulkan` | the same with Vulkan |
| `blood run light2_check.main -- bounce-costs-off-d3d` | a lamp game that never enables bounce; `-vulkan` selects Vulkan |

The CPU and both backends also agree within 0.00005 for raw transport and the final cross filter, at three positive and negative
grid origins. Deliberately breaking alpha blending fails the door test; dropping world origins fails the motion test at both grid sizes; hard-coding the reflected share fails its scaling test; disabling
source visibility fails the sealed-room test. The tests of the changed packages run separately; full verification belongs to CI.
For this implementation, all 13 bounce proof tests passed, as did 121 lighting/rendering tests and 521 scene/CPU-picture tests.
On the final main base, the separate package counts are `light2` 19, `render` 102, `shot` 85, `sack` 436 and `light2_check` 41: 683 unique tests, all passing. Twelve scene tests require scheduler interleaving and ran in the VM; the others ran natively. Full CI verification is pending.

It is **off by default**. The square has 64 to 256 cells on a side and covers at least twice the view's longer side, with a power-of-two
world spacing. Thin walls can grow by a cell, and small doors can close. Crossing a zoom threshold changes that grid's approximation.
Only one reflection is carried, from the 64 most relevant lamps. Glowing ink does not become an emitter, and the CPU picture reports
that it omits the bounce. Storage buffers are separate; no atomics or read-write storage textures are used.
