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
