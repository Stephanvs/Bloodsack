# Lamps in flat games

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
