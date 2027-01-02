# Browser bindings and upload repair

The host now reuses bindings, texture views and a queued source arena. A game needs no changes. The accepted sea window means stay below the 4 ms page-work goal. The counters establish less host allocation; elapsed page work confirms the change within the limits below. [Complete paired samples](browser-frame-repair.json), [interactive CPU/count chart](browser-frame-repair.html), and the [first comparison](browser-frame-before.md).

| Scene | Before page ms | Repaired page ms | Paired change ms | CPU load before / repaired |
|---|---:|---:|---:|---|
| lamps 1080p | 3.75 [3.59..3.85] | 2.95 [2.72..3.02] | -0.87 [-0.91..-0.73] | 15.9..22.4% / 11.8..27.7% |
| sea 720p | 3.37 [3.36..3.45] | 2.30 [2.12..2.59] | -1.07 [-1.24..-0.86] | 51.4..64.9% / 39.9..59.7% |
| sea 1080p | 3.05 [2.60..3.90] | 2.21 [2.19..2.54] | -0.51 [-1.71..-0.39] | 29.2..47.4% / 35.8..53.3% |

Each value is the median of three 60-frame window means, with their full range. One card turn per scene measures old/new in AB, BA, AB order on the same live game, renderer and device. Sea completes all three pairs at 720p, then all three at 1080p. Both methods warm for 30 frames at each size before measurement. Lamps use their authored End and Play again action between pairs, outside measurement, to keep the measured windows in Play without replacing the game or device. Every accepted frame draws the complete scene without a validation guard. API counters run in both windows; GPU timestamps and per-call timers do not run in these windows. These are shared-machine measurements, not quiet-computer results or three independent fresh-device repetitions.

Every window retains its own CPU-load sample. Load differs within several sea pairs, so no fixed speedup factor is isolated. The 720p pair with higher load on the repaired window (59.7% versus 51.4%) still saves 0.86 ms; two 1080p pairs also improve while the repaired window has higher load. The live game keeps updating: its star motion changes indexed vertex-instance totals and upload bytes slightly. The data retains those differences rather than treating scene inputs as frozen. Sea has two fixed-mesh floating bodies. The old/old picture control below uses frozen inputs separately from these live timing windows.

| Exact per-frame operation | Lamps before / repaired | Sea before / repaired |
|---|---:|---:|
| Bind groups created | 253.00 [253..253] / 0.63 [0..45] | 107.00 [107..107] / 0.00 [0..0] |
| Empty groups created | 39.00 [39..39] / 0.00 [0..0] | 37.00 [37..37] / 0.00 [0..0] |
| Views created | 72.00 [72..72] / 2.00 [2..2] | 43.00 [43..43] / 2.00 [2..2] |
| Buffers created | 1.00 [1..1] / 0.00 [0..0] | 1.00 [1..1] / 0.00 [0..0] |
| New buffer bytes | 31,126.76 [30,720..31,232] / 0.00 [0..0] | 13,312.00 [13,312..13,312] / 0.00 [0..0] |
| Mapped ranges | 1.00 [1..1] / 0.00 [0..0] | 1.00 [1..1] / 0.00 [0..0] |
| Unmaps | 1.00 [1..1] / 0.00 [0..0] | 1.00 [1..1] / 0.00 [0..0] |
| Queued buffer writes | 0.00 [0..0] / 1.00 [1..1] | 0.00 [0..0] / 1.00 [1..1] |
| Queued bytes | 0.00 [0..0] / 31,257.60 [30,720..31,488] | 0.00 [0..0] / 13,312.00 [13,312..13,312] |

Means with every-frame [minimum..maximum], over all 180 frames per method. The live game keeps advancing between windows; the work below is retained alongside the factory counts. Per-kernel dispatch and workgroup totals also remain in the data.

| Recorded work/frame | Lamps before / repaired | Sea 720p before / repaired |
|---|---:|---:|
| Render passes | 27.00 [27..27] / 27.00 [27..27] | 24.00 [24..24] / 24.00 [24..24] |
| Compute passes | 29.00 [29..29] / 29.00 [29..29] | 9.00 [9..9] / 9.00 [9..9] |
| Direct draws | 44.00 [44..44] / 44.00 [44..44] | 18.00 [18..18] / 18.00 [18..18] |
| Indexed draws | 45.00 [45..45] / 45.00 [45..45] | 5.00 [5..5] / 5.00 [5..5] |
| Indexed vertex instances | 107,563.80 [107,280..107,748] / 107,726.60 [107,316..108,036] | 324.00 [324..324] / 324.00 [324..324] |
| Compute workgroups | 252,202.00 [252,202..252,202] / 252,202.00 [252,202..252,202] | 44,123.00 [44,123..44,123] / 44,123.00 [44,123..44,123] |

Before, the source arena is a newly mapped buffer each frame. After, one `queue.writeBuffer` snapshots the borrowed CPU bytes into a retained source buffer. Encoder copies still upload each target at its recorded command position; target updates have not been moved ahead of intervening reads. Submitted work orders the next source-arena write after earlier uses. A larger arena retires its predecessor only when prior queued work completes. The byte traffic has not been removed.

`FRAME_ARENA_LIMIT` caps each retained source arena at 1 MiB, well above the counted 13 to 32 KiB ordinary-frame traffic. Larger loading uploads use their own mapped source, aligned to four bytes, and retire it after their submit completes. They do not round a loading spike up into permanent game memory. `cacheReport().arenaBytes` counts owned source arenas, including a predecessor waiting for queued retirement; `memoryReport().buffers` and `total` include those bytes. A grow can temporarily own both old and new small arenas until the older work completes.

The warmed games retain lamps 524288..524288 bytes, sea 262144..262144 bytes. These are retained loading/steady-state capacities, not just the bytes written by one frame, and are included in browser memory totals.

Bind-group keys include pipeline, group, binding number, GPU resource identity, uniform offset and size. Views include mip, layer and whole/single selection. Each pipeline/group slot retains at most 32 bind groups; each texture retains at most 64 views. Dropping buffers, textures, samplers or pipelines releases their cached bindings, including bindings to views already evicted from the view map. Device close clears the caches and retires the arena.

The unchanged-host lamp profile found 253 bind groups per frame, 72 view requests and one mapped upload buffer. Inclusive `groups()` cost about 1.25 ms of a 3.1 ms step in that lower-load profile; those times overlap other wrapped calls and must not be added together. The final pairs use the joined baseline, whose equal-size copy path differs slightly from the earlier attribution source. `stretch` and opcode 23 are unchanged by this repair.

## Picture, lifetime and recovery checks

The oracle saves the fixture's WebAssembly memory and copyable GPU buffers/textures, then runs old, old control and repaired cached draws from those same saved inputs on one device. The old/old control must first reproduce exactly. This is a test-only rollback, with destruction deferred until the device closes and the driver clock pinned during the oracle. It does not change delivery code and is not used for timings. The final sea control requests no optional features and verifies exactly eight storage buffers and four writable textures per shader stage. The browser reports its implicit `core-features-and-limits` marker; no optional rendering feature is requested. This is a functional control on a desktop adapter, not a phone performance measurement.

| Scene, 480 x 270 | Old / old control / repaired PNG SHA-256 prefix |
|---|---|
| Four lamps | `8af99d18b36ef607`, all three identical |
| Sea | `c8337b3f32f2ca61`, all three identical |
| Sea, baseline limits | `ff2ddebf45f6aba9`, all three identical |

The ordinary lamp and sea controls in this table are from the preceding cache revision, before the loading-arena cap. The final minimum-device sea control uses the capped revision. The lamp oracle predates the harness's top-level module-hash field; its driver file stayed unchanged between that run and the earlier hash-recorded sea check. Both PNG bytes and decoded pixels agree within each control. These checks cover one warmed scene state each, not every possible game frame.

A separate real-device minimum-limit control uploads a 2 MiB patterned texture, then makes 100 small draw submissions. Every uploaded texel and the final ordinary blue picture match their expected bytes. The two 2 MiB loading buffers are both destroyed after completion; the retained arena is only 32768 bytes, against the 1048576 byte cap. This still has transient loading and padding memory; it removes permanent retention of the loading spike.

The live test uses normal destruction and no rollback: 3,600 requestAnimationFrame-paced frames, 300 actual canvas resizes and 200 input changes whose saved `shown` value is verified. At cycles 10, 20, 30, 40, 50, 60, 70, 80, 90 and 100 the counts are identical:

| Pipelines | Bind groups | Layouts | Views | Arena buffers | Arena bytes | Objects |
|---:|---:|---:|---:|---:|---:|---:|
| 24 | 152 | 77 | 77 | 1 | 262144 | 184 |

The separate device-loss check destroys the live device, rebuilds graphics in 1 attempt, preserves the exact game snapshot and presents a nonblank complete scene with no diagnostics. The old device retains zero groups, views, pipelines, objects or arena buffers. Recovery resets renderer history; equality of its temporal pixels to the previous device is not asserted. This tests one loss, not an indefinitely repeated-loss loop.

## Device clocks and the first table

A read-only 200 ms clock/power log accompanied the profiled sea turn. During its 720p CPU window the card reported P5, graphics 1035 MHz, memory 810 MHz and 57.43..59.67 W. During the 1080p CPU window it reported P3, graphics 1530 MHz, memory 5001 MHz and 94.94..111.79 W. The GPU windows also differed: P5 at 855..1035 MHz and P3 at 840..900 MHz respectively. All samples, including startup, are retained in the JSON.

This establishes uncontrolled device-state variation. It does not prove which state caused any particular inversion in the first table, nor establish energy per frame. GPU scene rankings remain withheld. The earlier ordinary/baseline sea comparison also remains confounded by disjoint CPU-load ranges.

## Save power

| Sea at a 1080p canvas | Full resolution | Save power |
|---|---:|---:|
| Solid target | 1920 x 1080 | 960 x 540 |
| Page work ms | 3.04 [2.95..3.31] | 3.23 [3.18..3.36] |
| CPU load | 86.14 [83.42..89.94]% | 90.74 [85.21..94.67]% |
| Render passes/frame | 24.00 [24..24] | 24.00 [24..24] |
| Compute passes/frame | 9.00 [9..9] | 9.00 [9..9] |
| Direct draws/frame | 18.00 [18..18] | 18.00 [18..18] |
| Indexed draws/frame | 5.00 [5..5] | 5.00 [5..5] |
| Compute workgroups/frame | 99,483.00 [99,483..99,483] | 49,233.00 [49,233..49,233] |
| Queued writes/frame | 1.00 [1..1] | 1.00 [1..1] |
| Queued bytes/frame | 13,312.00 [13,312..13,312] | 13,312.00 [13,312..13,312] |

The quality experiment uses the existing Full resolution and Save power page choices, three alternating pairs in one turn, on the same sea game and device. Each choice gets 60 warm and 60 measured live frames. It verifies the actual solid target dimensions, not only the requested setting. Text and the canvas retain 1920 x 1080 pixels. This is a quality/work tradeoff and does not promise equal pictures.

Compute workgroups count launches, not individual ray traversal steps or active GPU cycles. This experiment does not measure battery life or energy per frame.

Save power does not lower page work in this batch: its median is 3.23 ms versus 3.04 ms for Full resolution, with mixed paired changes under high system load. Recommend the existing choice when reducing scene work matters: it draws one quarter as many solid pixels, roughly halves compute workgroup launches here and caps near sun-shadow maps at 1024. This is a work-reduction option, with no demonstrated CPU speedup or measured battery-life gain. No default is changed here.

Low reflections remain a separate game choice: four nominal private bytes per drawn pixel instead of High Screen's 23 before reuse, with no kept reflection history or scene rays. That is a counted memory reduction already documented in [mirrors-low.md](mirrors-low.md), with noisier small bright sources. This repair does not make the page's Save power choice select Low mirrors. The mirror fixtures replace the whole Player in their loan callback, so a one-off page quality request is not a valid quality A/B for them. A paired Low/High mirror policy measurement and a Dynamic Low tier measurement remain outside this handover; neither receives a timing promise.

## Before the loading-arena cap

| Scene | Before page ms | Uncapped cache page ms |
|---|---:|---:|
| lamps 1080p | 3.72 [3.37..7.84] | 2.66 [2.20..2.82] |
| sea 720p | 2.37 [1.72..3.81] | 1.88 [1.15..3.16] |
| sea 1080p | 2.36 [1.78..3.84] | 1.85 [1.60..2.91] |

The earlier cache revision retains the largest upload until close. It is superseded because a one-time 70 MiB asset upload could retain a rounded 128 MiB source buffer. Its six independent card turns remain in the data, with all samples and clocks. The second lamp turn changes load from about 20% in the repaired window to 70% in the old one; that timing pair is confounded. The other two lamp pairs have close loads and save 1.06 and 1.18 ms of page work. Those prior figures do not replace the capped revision's main table.

## Scope and reproducibility

Production changes are confined to `engine/web/wgpu.mjs`. The green baseline is `f2c9c47143e46d8dea604c6ed3bc72f6ca1e0a92cfcbcd93d1db7c3096337f87`; the capped source is committed in `57709fb920f91fdeb0922b53644e5791c3bbe6ec9bc9e19c1372ee213cfd5b59`. Exact before/candidate module hashes and the reused game, host and page payload hashes are in the data. The candidate module is SHA-256 `7b5345d8061daa347f6cdde16fc975d86725b853a90ac3a95e958e9bacaf135f`. No native performance change is claimed.

Pairs reuse the first comparison's game, host and page deliveries and overlay the before or candidate WebGPU module. They isolate this transport change; they do not measure other joined work added since those deliveries were built.

The final WebGPU unit suite passes 25 tests. Deliberate faults were caught and restored for uniform range keys, view layer keys, the binding budget, smaller reused arena prefixes, the view budget, evicted-view ownership, the loading-arena cap, retirement of large sources, temporary-binding cleanup and arena memory accounting. A five-mip, sixteen-layer unit control forces view-map eviction and checks that the persistent sampled view and bind group remain valid, then release on texture drop. The real GPU bridge proof covers ordered target uploads, distinct uniform offsets, consecutive submissions, the large texture and asynchronous packed readback. Six paired-data tests reject missing or partial frames, inconsistent per-frame counts, wrong dimensions or pairing, mixed hashes, missing trials and a quality request that leaves the actual target unchanged. The existing GPU memory-inventory test also passes, as do six first-table validator tests, two clock parser tests and the profiling wrapper test. Every final window reconciles its per-frame counters and uses the same before/candidate module hashes and per-scene WebAssembly payload.

Full repository verification remains pending CI.
