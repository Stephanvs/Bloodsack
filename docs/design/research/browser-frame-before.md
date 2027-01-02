# Browser running-picture costs before performance repairs

First look; three turns; milliseconds per frame, median [minimum..maximum]; no rankings from the Edge GPU column. [Samples and provenance](browser-frame-before.json) · [Method and limits](frame-cost-method.md) · [Interactive CPU chart](browser-frame-before.html)

Screen High reports 3.68 ms of GPU elapsed time at 720p but 1.83 ms at 1080p, and terrain reports 2.25 versus 1.52 ms; these inversions need an explanation outside pixel count. Ordinary sea at 720p uses 3.53 ms of page work at 56..82% system load, versus baseline sea at 2.24 ms and 13..36%, so that difference cannot isolate the rendering limits.

| Scene | Pixels | Edge page ms | D3D12 CPU ms | Edge GPU ms | D3D12 render proxy ms | CPU load Edge / native |
|---|---|---:|---:|---:|---:|---|
| 3D starter, Play | 1280 x 720 | 2.37 [1.58..3.99] | 0.87 [0.76..1.03] | 3.16 [0.59..4.23] | 1.93 [1.56..2.32] | 4..100% / 11..26% |
| 3D starter, Play | 1920 x 1080 | 2.52 [1.63..3.43] | 0.88 [0.85..0.94] | 3.24 [2.45..6.57] | 1.15 [1.15..2.99] | 4..93% / 14..22% |
| Large mirror room, Low | 1280 x 720 | 2.01 [1.61..2.54] | 0.66 [0.36..0.94] | 2.91 [0.37..2.99] | 0.38 [0.35..0.96] | 23..65% / 1..47% |
| Large mirror room, Low | 1920 x 1080 | 2.12 [1.84..2.27] | 0.61 [0.43..1.31] | 4.46 [2.16..4.85] | 1.77 [0.67..1.79] | 20..55% / 3..83% |
| Large mirror room, Screen High | 1280 x 720 | 1.72 [1.57..3.43] | 1.02 [0.99..1.69] | 3.68 [3.65..3.83] | 0.54 [0.52..3.54] | 17..93% / 38..90% |
| Large mirror room, Screen High | 1920 x 1080 | 2.18 [1.69..3.89] | 0.89 [0.70..3.56] | 1.83 [1.80..2.01] | 0.99 [0.98..1.02] | 13..93% / 23..87% |
| Large mirror room, ScreenAndRays High | 1280 x 720 | 2.51 [2.02..4.16] | 1.72 [0.99..2.60] | 4.19 [2.32..5.18] | 0.66 [0.64..4.48] | 13..85% / 28..82% |
| Large mirror room, ScreenAndRays High | 1920 x 1080 | 3.53 [3.17..5.35] | 1.17 [0.79..2.15] | 3.66 [2.71..3.75] | 1.21 [1.19..1.64] | 17..95% / 19..81% |
| Starter, four High Dynamic lamps | 1280 x 720 | 6.46 [4.35..6.89] | 4.21 [1.80..5.03] | 4.58 [2.70..4.63] | 2.26 [2.25..4.10] | 48..100% / 33..79% |
| Starter, four High Dynamic lamps | 1920 x 1080 | 6.24 [4.45..6.28] | 2.19 [1.78..3.73] | 3.82 [3.52..3.97] | 3.50 [3.31..4.63] | 46..97% / 27..81% |
| Four-material terrain | 1280 x 720 | 2.51 [2.25..3.54] | 2.94 [1.19..3.86] | 2.25 [0.65..5.02] | 1.03 [0.71..3.57] | 24..76% / 38..97% |
| Four-material terrain | 1920 x 1080 | 2.86 [2.53..2.96] | 2.57 [1.80..3.79] | 1.52 [1.43..2.64] | 2.14 [1.83..3.06] | 50..75% / 81..85% |
| Sea, two floating bodies | 1280 x 720 | 3.53 [3.42..3.75] | 2.31 [2.23..2.57] | 4.30 [4.19..4.54] | 0.97 [0.90..1.00] | 56..82% / 65..73% |
| Sea, two floating bodies | 1920 x 1080 | 3.57 [3.28..3.78] | 1.91 [1.29..3.05] | 4.08 [3.31..4.12] | 1.84 [1.81..2.90] | 75..89% / 36..72% |
| Pond, pour and crate (no glass pane) | 1280 x 720 | 3.32 [2.69..5.12] | 1.16 [1.10..1.23] | 3.12 [1.60..5.19] | 0.97 [0.96..3.22] | 23..90% / 24..37% |
| Pond, pour and crate (no glass pane) | 1920 x 1080 | 3.12 [2.59..4.54] | 1.08 [0.98..1.54] | 3.37 [1.93..4.44] | 2.51 [1.69..3.10] | 27..81% / 13..42% |
| Starter, baseline limits | 1280 x 720 | 2.67 [2.41..3.22] | 0.87 [0.76..1.03] | 3.46 [1.05..3.64] | 1.93 [1.56..2.32] | 26..64% / 11..26% |
| Starter, baseline limits | 1920 x 1080 | 2.29 [2.02..2.49] | 0.88 [0.85..0.94] | 2.85 [1.82..3.23] | 1.15 [1.15..2.99] | 11..45% / 14..22% |
| Sea, baseline limits | 1280 x 720 | 2.24 [2.13..2.41] | 2.31 [2.23..2.57] | 1.18 [1.01..4.30] | 0.97 [0.90..1.00] | 13..36% / 65..73% |
| Sea, baseline limits | 1920 x 1080 | 2.40 [2.32..3.90] | 1.91 [1.29..3.05] | 4.08 [3.72..4.24] | 1.84 [1.81..2.90] | 16..92% / 36..72% |

At 720p/1080p, the starter (2.37/2.52 ms of page work) and Low mirror room (2.01/2.12 ms) are cheap compared with the heavier scenes.
Four High Dynamic lamps are dear (6.46/6.24 ms), while ScreenAndRays High costs 2.51/3.53 ms in the room whose large mirror fills much of its picture.
The starter, Low mirror room and pool cost 2.7 to 3.5 times their matching native CPU work; the table keeps browser GPU timestamps separate from the native rendering completion proxy, and the wide load ranges limit smaller comparisons.
