# The tile guide through ordinary delivery

2027-01-02. Runtime source: `e1eef2db605295d86e4ec0f52824fd766fc47d0189c93073acb0ee4163986fbe`,
on joined `3bd40a0dc7b48a22843f6d627eeac545d5c8892d34a319daa913c8d703607970`.
This follows up the synthetic [reading proof](tile-stream-reading.md) with the guide's real files.
The engine's production hosts have no added measurement state or calls.

## From a new game to files

The actual sequence was `sack new mine`, `sack add worlds`, the program and test from
the guide, its exact two-pixel PNG, and `sack tiles --function mine.source --out assets/mine`.
The bounds were -2048 through 2047 on both axes: 16,777,216 cells in 1,024 present pages.
The maker took 49.558681 seconds including its first generated-program build. The compiler
reported that build as 40 seconds, rounded; this does not establish an exact generation-only time.
Creating the game took 0.895604 seconds and adding the package 0.170679 seconds.
The literal final `sack run --measure 1020 --silent --hand ...` also completed: 180.25748 metres,
no later Loading tiles frame, and the complete picture at 769.496 ms after SDL initialization.
That command took 45.647160 seconds including its cached native build and the 17-second walk;
it is separate from the prebuilt-route startup clock below.

The 1,026 output files have 69,320,937 content bytes and 71,340,088 allocated bytes, including
the index and maker marker. Allocation was read from each file's standard file information;
directory metadata and filesystem journal costs are excluded. All 1,024 pattern pages use the
67,664-byte raw form. A uniform page is 68 bytes, or 2,132 bytes with its exact differing halo;
an empty core has no entry or file even when its own halo is nonempty. The larger
-8192 through 8191 bounds have sixteen times the cells and about 1.1 GB for this pattern.

## Live native routes

The private generated project uses the ordinary `platform.play` entry, `--measure 1020`,
`--silent`, real `Files` reads and the default 64 MiB source allowance. A hand recording waits
120 frames, then holds D for 900 frames. Shift changes the copy's speed from 12 to 100 m/s.
The native binary was built before timing. The three pairs ran in order 12/100, 100/12,
12/100, in one 109.4-second graphics turn. These are fresh process starts with shared
compiler, filesystem and graphics-driver caches left in place.

First complete means a successful submitted scene with the atlas present, tile draws and no
Loading tiles label; the GPU is waited once for that picture. Its clock starts just after SDL
initialization, before opening the window/device/renderer. Walking work starts before game
advance and ends after command submission, including ordinary read delivery and page adoption.
Completion gap is the interval between consecutive submissions; it includes pacing and scheduling.
Neither walking maximum waits for the GPU every frame. All 900 walking frames count, without
trimming outliers. The private draw assertion checks the completion probe against the actual
Loading tiles label in every draw. No sound reaches a speaker.

| Round | Speed, m/s | First complete, ms | Longest walking work, ms | Longest completion gap, ms | Later Loading tiles frames |
|---|---:|---:|---:|---:|---:|
| 1 | 12 | 803.841 | 108.997 | 154.820 | 0 |
| 1 | 100 | 550.632 | 12.748 | 26.456 | 0 |
| 2 | 100 | 729.294 | 11.644 | 23.284 | 0 |
| 2 | 12 | 684.918 | 8.050 | 20.422 | 0 |
| 3 | 12 | 892.004 | 28.805 | 35.063 | 0 |
| 3 | 100 | 805.599 | 22.990 | 40.536 | 0 |

The 109 ms work outlier is retained. The test did not attribute it to a particular system or
host delay. The 12 m/s routes covered 180.08 to 195.82 metres; the 100 m/s routes covered
1,502.03 to 1,513.68 metres. Real clock pacing accounts for the differing distances in a fixed
number of frames. No visible page was pending after the initial complete picture. A source may
still have pending prefetch, so `ready()` is deliberately not the complete-picture marker.

## Native stage diagnosis and admission repair

Three further runs repeated the same first 12 m/s route, each with a fresh process and empty
process-local file and renderer caches. OS file and driver caches were left alone. Private
instrumentation split game advance, selection/adoption, decode, halo checks, chunk construction,
host preparation, painting, submission and post-draw work. It also read the current thread's
CPU time and cycle count. CPU-time accounting has a 15.625 ms quantum on this system, so a zero
delta alone does not mean zero CPU work.

Those three longest walking frames were 43.5260, 48.3277 and 36.7818 ms. None adopted a page;
all had zero new pipeline misses and an already loaded atlas. The 48.3277 ms frame used
21.05 million thread cycles and had no credited CPU-time tick, while ordinary frames had a
median 13.20 million cycles. The delays moved among preparation, game drawing and painting.
That supports wall-time stalls outside the page workload in these repeats. The original
uninstrumented 108.997 ms frame cannot be attributed retroactively; it did not recur in the
three diagnostic repeats or the three repaired repeats below.

Inspection found a separate fixed cost: every flat frame called `render.has_space`, which built
the entire provided pipeline inventory to answer one boolean. The coordinator measured it at
1.88 ms per frame and repaired it in `e17894b2`. The readings on this page precede that joined
repair. No production renderer or platform source was changed in this follow-up.

Adoption itself did need a repair. In the first diagnostic runs, 12 walking page adoptions took
2.0222 through 4.0792 ms, median 2.5882 ms. Decode cost about 0.4 to 0.9 ms, with 1.5 to 2.8 ms
spent constructing and revalidating the sixteen chunks. The stream had copied the already
validated cells with `Chunk.make`, then scanned them again in public `put_chunk` to validate
IDs and construct geometry marks.

The private validated-page path now copies cells and constructs whole/rim geometry marks in one
pass, then installs the checked chunk. Public `put_chunk` retains its complete input validation.
Source budgets, one-reply adoption, page visibility and checkpoint formats are unchanged. The
new test compares every cell, filled count and whole/rim mark against independent ordinary
cell edits, including clipped pages at negative coordinates. Deliberately removing a corner
mark makes that test fail at runtime.

| Repaired diagnostic run | Longest walking work, ms | Longest page adoption, ms | Longest chunk construction, ms |
|---|---:|---:|---:|
| 1 | 6.9006 | 1.7668 | 1.0173 |
| 2 | 21.4363 | 1.6305 | 0.9394 |
| 3 | 5.2523 | 1.7055 | 0.9441 |

All 12 repaired walking adoptions finished below 2 ms. The 21.4363 ms frame adopted no page and
had zero pipeline misses. Neither the old 12 to 29 ms peaks nor this remaining wall-time peak
establish a repeated 12 to 29 ms page-adoption cost.

## Ordinary headless Edge delivery

The generated project was built with ordinary `sack build --web`. Each sample served the entire
70.8 MB delivery from its real files on localhost, and opened a fresh muted headless Edge process
and profile at 1280 by 720 pixels. The stock live `Host.start` loop advanced the game; no synthetic
steps, file replies, cached redraws or hand-driven page arrivals were used. Each walk held D for
15 seconds of wall time after the first complete picture; Shift selected 100 m/s. Pair order was
12/100, 100/12, 12/100, with one shared graphics turn per pair.

First complete is a GPU-completed basic frame whose tile probe is complete and whose atlas has
arrived, measured from page navigation. The probe is checked against the actual Loading tiles
label in the private draw copy. Work measures the synchronous host step. The inspector reads
the small state dump after every step; its separate maximum was 0.2 through 1.2 ms across these
samples. Inspector observation is enabled, so this is not a claim about a completely unobserved
browser's cost. Step gaps include that observation and live-loop scheduling; GPU-completion gaps
come from the normal renderer's completion callback. No screenshots were taken during timing.

| Round | Speed, m/s | First complete, ms | Longest host work, ms | Longest step gap, ms | Longest GPU-completion gap, ms | Later Loading tiles frames |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 12 | 1200.500 | 3.800 | 17.200 | 21.100 | 0 |
| 1 | 100 | 1087.500 | 2.900 | 17.100 | 21.100 | 0 |
| 2 | 100 | 1125.100 | 4.000 | 17.100 | 20.000 | 0 |
| 2 | 12 | 1226.100 | 4.700 | 17.500 | 60.400 | 0 |
| 3 | 12 | 1412.500 | 5.200 | 17.500 | 20.200 | 0 |
| 3 | 100 | 1241.200 | 4.600 | 17.100 | 21.800 | 0 |

All six samples had zero renderer errors, zero game problems and zero presented Loading tiles
frames after the initial complete picture. The 60.4 ms GPU-completion gap is retained; the
corresponding sample's host work and step gaps stayed below 4.7 and 17.5 ms. The 12 m/s walks
requested 20 real page files, 1,353,280 bytes; the 100 m/s walks requested 64, 4,330,496 bytes.
The actual routes covered 180.80 through 180.99 metres and 1,504.95 through 1,504.97 metres.
The delivered Wasm was 1,408,140 bytes. One adoption per picture and four in-flight reads were
sufficient under these conditions; slower storage or a wider/faster camera can still outrun them.

## Fresh starter comparison

The before source is `acf514a0`, before the tile delivery's worlds dependency. After uses this
follow-up's one-pass source. Both use the same unchanged sack runner, restored/copied engine
and tool sources as appropriate, the same namespace `fresh`, and fresh never-queried/never-built
project directories. The command is `sack run --offscreen --silent --frames 1`, timed through
exit from its first hidden frame, including compiler and tool startup. The shared compiler
artifacts were prepared for both variants first; no shared, filesystem or driver cache was cleared.

One excluded after preparation reached a complete 105-second compiler build but its outer
110-second wrapper timed out. No game process remained. The excluded before preparation
completed in 38.756134 seconds. Neither is included in the paired comparison.

| Pair | Order | Before, seconds | After, seconds | After minus before, seconds |
|---|---|---:|---:|---:|
| 1 | Before / after | 30.927611 | 31.506342 | +0.578732 |
| 2 | After / before | 36.019975 | 36.135522 | +0.115547 |
| 3 | Before / after | 32.682044 | 39.385315 | +6.703271 |

The median paired difference is +0.578732 seconds and the mean is +2.465850 seconds. The third
pair's difference was in compilation (the tool reported 30 versus 36 seconds), rather than the
game frame. A further reverse-order diagnostic completed after in 49.800565 seconds; before
exceeded its remaining 68.198460 seconds of the 118-second turn. That incomplete/censored pair
is excluded from the three-pair statistics. No hidden game or compiler for `fresh.main` remained.
It reverses the direction of the large difference, but supplies no exact fourth paired value.
These readings do not establish a stable two-second worlds penalty. The current starter package
closure is retained, with the median, mean and outlier reported separately rather than an
unqualified claim that every first start costs less than two extra seconds.

The [structured readings](tile-guide-delivery/readings.json) retain the complete three pairs,
the censored diagnostic, individual walks, slow diagnostic frames, all measured adoptions and
the mutation outcomes. The [interactive chart](tile-guide-delivery.html) compares the readings.

## Reproduce

Build the branch's sack binary, then run `python tools/core/tile_delivery.py author SACK` and
`python tools/core/tile_delivery.py prepare`. The author phase requires a new unused directory;
the other phases retain its page files. `inventory` reads the exact file and allocation sizes.
Run `native-all` through the shared graphics-turn wrapper; it caps the six routes at 110 seconds.

In the generated project, run `SACK build --web`, then run
`node tools/web/tile-delivery.mjs DELIVERY REPORT.json ROUND SPEED` through the same wrapper.
The Edge helper opens and closes its own fresh muted headless process/profile; no existing tab
or browser is used. It serves the ordinary delivery's actual files on a private localhost port.

`starter-prepare SACK` prepares one warm-up pair and three fresh pairs. `starter SACK ROUND MODE`
runs a single first start, where ROUND is 0 through 3 and MODE is before or after. Run both warm-up
members first, then alternate before/after, after/before, before/after for the measured pairs.
Each sample needs a new store. `mutations` deliberately breaks three compact-format guards,
requires runtime test failures and restores the original file bytes in a finally block.

Full repository verification remains for CI. This follow-up adds no streamed collision or editing.

## Checks on the measured source

- `worlds`: 157 native tests passed.
- `sack_tool`: 204 native tests passed; one Linux-only case was skipped on Windows.
- The guide's test passed in the actual generated game, and its normal native/browser entries built.
- API documentation check passed.
- Three deliberately broken compact guards failed at runtime: canonical checksum, empty-core
  halo handling and nonuniform raw fallback. A broken corner mark failed the independent chunk
  oracle. All source bytes were restored after each mutation.

These package runs precede the requested rebase onto joined
`f2709ef34d502fae4db185bfa0367c1b2ac1d886afe1d96c1761a3d09aef3c13`.
The three recorded runtime file hashes (page construction, residency and format) still match
after rebasing. API generation/check passes on the combined source. New-base verification
remains with CI.
