# Terrain uploads

`ground.show` keeps a terrain copy and a compact height and hole buffer. A small edit copies only
the changed 32-cell tiles into that copy, uploads their rows, and updates the hole-count parents.
Each parent above a tile is just one cell. Border heights reach both neighbours. The buffer itself
stays in place. Unchanged terrain sends no data and makes no heap allocations after the previous
frame's changed flags have been cleared.

Only changed tiles reject temporal history. The fragment reads its own tile flag, including when
a distant detail patch spans several tiles. New terrain, resized terrain and a new device still
reject all previous pixels. The surface and both shadow pipeline specifications are separate
functions so a host can prepare them before drawing.

## One hole per frame

The offscreen `ground_check.uploads.main` program draws 1024 by 1024 cells at 1920 by 1080 with
native Vulkan. Each frame opens a new, deterministic single-cell hole. There is no sun, so this
isolates uploads and the ordinary terrain surface from asynchronous far-shadow rounds. CPU elapsed
includes the edit, lending, drawing and waiting for submission. GPU elapsed is the complete driver
group. Byte counts run separately through `gpu.Summed`; timed runs do no driver hashing.

The frozen before executable uses terrain commit
`55e43ddd7279c8f5350fd728f8f37a0813f10cedb5526be0b48fa1c5da27cc96`.
The after executable uses the row uploads and local history change. Both were built in release
mode with Blood 0.0.27. Four executions ran in order before, after, before, after within one
exclusive graphics-card turn. Each execution has five rounds; a round warms three frames then
takes the upper median of twelve edited frames. Values below are medians of those five rounds.

| Execution | CPU ms per frame | GPU ms per frame |
|---|---:|---:|
| Before 1 | 15.7917 | 0.789920 |
| After 1 | 1.0482 | 0.279040 |
| Before 2 | 16.2013 | 0.790976 |
| After 2 | 1.0220 | 0.278336 |

Total driver traffic per edited frame fell from 9,870,136 to 85,076 bytes, a 99.14% reduction.
The old compact terrain data alone was 9,794,904 bytes. Uniform traffic is included in both
driver totals. An edit beside a tile boundary can touch several tiles and therefore upload more.
These are complete frames for this small benchmark, not a promise for every game.

## Checks

The CPU checks compare every height, border and hole-count parent after several edits with a
fresh complete buffer, and read the simulated GPU buffer back to check row offsets. They cover
resizing, replacement, device changes, and unchanged frames with zero driver calls and heap
allocations. Native D3D12 and Vulkan checks read motion: an edited tile rejects its old pixels,
an unchanged tile keeps its history, and the edited tile accepts history again next frame.
Deliberate faults remove tile refresh, break an ancestor sum, shift upload offsets, omit the
edited history flag and cut history everywhere; the corresponding checks must fail.

## Four ground materials

`ground.Style.layers` supplies up to four colour, normal and optional height pictures, each with a
roughness and a size in world metres. Low, high and steep material placement needs no painting.
`Terrain.paint_weights` stores optional four-byte cell mixes; an all-zero cell keeps those automatic
rules. The shader interpolates cell weights and uses picture height, or colour brightness, to keep
detail along a material seam. Painting changes appearance stamps, with neighbouring cells included,
so geometry and physics stamps stay unchanged while affected pixels reject old history.

Two scales, a rotated second sample and smoothly blended offsets in neighbouring regions break
repeated landmarks. The normal of the rotated sample is turned back before blending. Images keep
mip chains. Host-loaded normal and height pictures recover their numeric values before generating
those mips, so sRGB image loading cannot bend a flat normal. A pending image keeps the plain default
until real pixels arrive. Empty layers keep the plain fragment shader, bindings and terrain buffer;
they do not allocate material images or a painted-weight buffer.

`ground_check.materials.main pictures PREFIX` writes near and far comparisons in daylight and under
a warm point lamp, at 1920 by 1080. The terrain is a deterministic 256-cell hill with automatic high
and steep regions and a painted moss patch. The textures come from periodic fBm, not external art.
`ground_check.materials.main time` draws those same eight modes with native Vulkan. In each mode,
five rounds warm three frames and take the upper median of twelve measured frames. The table gives
the median of those five round medians, during one exclusive graphics-card turn. Texture creation,
map conversion and mip generation are warmed before the measured frames.

| View and light | Plain frame ms | Layered frame ms | Plain terrain ms | Layered terrain ms |
|---|---:|---:|---:|---:|
| Near, daylight | 0.354304 | 0.924320 | 0.086400 | 0.657024 |
| Near, lamp | 0.242432 | 0.762144 | 0.086208 | 0.614144 |
| Far, daylight | 0.340960 | 0.679648 | 0.089568 | 0.428704 |
| Far, lamp | 0.226336 | 0.570016 | 0.086176 | 0.427904 |

This adds about 0.57 ms near the hill and 0.34 ms far away in daylight. Materials and lighting can
change the cost. The sun's far-map rounds cause some variation in the complete daylight frame.
The per-pass numbers separate that work from the material surface. The optional GPU cell weights
cost four bytes per cell; the terrain keeps another four bytes per cell only after mixed painting.
Each distinct material map also keeps a mip chain. A new style or newly arrived map may need a
pipeline or image conversion before it reaches these steady timings.

Known-answer checks cover normalised paint, cell-centre interpolation, automatic low/high/steep
weights, equal-version component replacement, seam history and saved mixes. Native D3D12 and Vulkan
read back known albedo, normal and roughness values, including opposite height maps at the same
painted seam. A native Vulkan image check shifts the pattern by fifty metres (25 complete repeats
of its first scale) and rejects repeated pixels. Deliberate faults remove paint history, saved
mixes, steep rock, height blending, numeric-map conversion and non-repeating sampling.
