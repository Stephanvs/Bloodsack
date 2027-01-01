# The sixteen kilometre landscape

`ground_source_check.landscape_page` supplies a 16,384 by 16,384 metre world from a formula.
It has three mountain masses, a winding valley, a plain and a depressed lake bed, with grass,
earth, rock and sand weights. No external height data or pictures are used.

The normal author command is:

```sh
sack terrain --function ground_source_check.landscape_page --pages 128 --out assets/valley
```

For short resumable preparation jobs, build `ground_check.landscape_bake.main`. Give its
executable `assets/valley FIRST COUNT 128`, at most 64 pages per job. Finish the 16,384 finest
pages, then each parent level in order. The manifest contains real immutable checksums;
`land.ground-index` is published only when all 21,845 entries are complete. Existing children
are checked against the manifest before a parent is derived. The full dataset occupies about
4 GB on disk. It is not retained in the game's memory.

Build `ground_check.landscape.main` and run:

```sh
landscape valley assets pictures/valley.png vulkan
landscape ridge assets pictures/ridge.png vulkan
landscape above assets pictures/above.png vulkan
landscape sun assets pictures/sun-selected.png vulkan selected
landscape missing assets pictures/missing.png vulkan
landscape sun assets pictures/sun-root.png vulkan root
landscape sun assets pictures/sun-truth.png vulkan truth
landscape walk assets pictures/walk.png vulkan
```

Each uses the real desktop host at 1280 by 720, with its window hidden and sound disabled,
and closes itself. `direct3d12` selects the other native backend. The missing-page variant
names an absent immutable file for fine page `(64,58)` in a separate index; the normal source
is unchanged. The walk crosses a fine-page boundary at 8 m/s after 400 warm-up frames.

Root, selected and truth pictures have the same paged surface and near shadows. A test-only
layer replaces the distant maps with the canonical 128-metre root mesh or ordinary one-metre
terrain. The ordinary truth uses eight 2048-cell tiles and checks that every far-map corner
fits their region. Those oracle buffers are extra proof memory outside the paged admission
limit; they are not part of the game's 384 MiB claim.

Build `ground_check.landscape_time.main` separately for timings. Its executable takes `assets`
and `still` or `walk`. It measures one continuous interval across 240 completed pictures after
400 settling pictures and 400 warm-up pictures. Divide `processor_ns_total` by 240 for the mean.
Per-picture pairs cover host input and pacing, update, loan and render recording before the
first submit, then complete host presentation including submit. The Windows-only proof clock reads kernel plus user processor
time of the drawing thread, excluding time descheduled or waiting on the driver. Its calls
are isolated in `landscape_windows.blood`; other systems name the unavailable proof clock.
The extra settling interval drains initial page uploads before the measured warm-up. The meter
starts the walk with an ordinary synthetic W press when sampling begins, so movement still uses
only game input and fixed ticks and crosses the intended page boundary. It rejects on-demand
program misses after preparation. Use the shared graphics-card turn when measuring. Picture writing is absent from this run.
The same low-overhead meter records drawing-thread cycles for per-picture peaks. Calibrate those
against the continuous processor-time and cycle totals of that same run; they remain estimates.
Compare the median and minimum of repeated complete runs. Do not sum the short nanosecond
intervals for a headline cost: coarse thread-time accounting and work between pictures can
make that sum misleading. Waiting contributes neither processor time nor thread cycles.

The meter also accepts a third argument, `none`, `ordinary` or `paged`, for the same spatial host
and view with no terrain, a 1024-cell ordinary terrain, or the complete paged source. The separate
`ground_check.landscape_profile.main` entry reports per-pass drawing-thread cycles and complete
processor time. Its optional fourth argument `fine` adds per-call probes and draw counts; those
probes have substantial overhead, so their absolute times are not production costs. Pass-only
measurements calibrate cycle totals against the run's aggregate processor time. Individual peaks
remain calibrated estimates rather than a finer operating-system processor-clock resolution.
