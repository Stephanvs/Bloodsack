# Browser terrain material calls

Bounded scale and projection loops reduce the isolated Edge compilation median
of `ground_layer_fs` from **8.013 s to 3.439 s** in three alternating pairs.
The shader keeps its sampling algorithm, materials, normals, height seams and
projections. Native shader payloads stay byte-for-byte identical. This change
does not yet let the first picture precede material compilation.

## The change and the alternatives

Only `SACK_WGSL` uses the new bodies. `pair` and `paired_normal` each loop over
one or two scale samples. `sample_wall` loops over one or two projections.
Each loop keeps one sampled-resource call site instead of duplicating its
callee. `scatter` stays unchanged, and the original native bodies remain in
the `#else` branches. There are no new shader entries, layouts or public APIs.

The first search used the same captured `ground_inline_instances_vs` /
`ground_layer_fs` descriptor, one pipeline at a time:

| Variant | Isolated compilation |
| --- | ---: |
| Original | 8.397 s |
| Loop/no-inline annotations | Identical generated WGSL |
| Scatter loop | 11.470 s |
| Scale loops | 6.531 s |
| Scatter and scale loops | 7.892 s |
| Projection loop | 3.603 s |
| **Scale and projection loops** | **2.393 s** |
| Layer-count loop | 4.920 s |
| Count, scale and projection loops | 2.484 s |

The finalist was then confirmed separately:

| Pair | Before | After | Execution order |
| --- | ---: | ---: | --- |
| 1 | 7.520 s | 3.073 s | Before, after |
| 2 | 8.013 s | 4.136 s | After, before |
| 3 | 10.994 s | 3.439 s | Before, after |

Fragment WGSL grows from 31,276 to 32,742 characters. The improvement comes
from call structure, rather than a shorter source string. The chosen generated
fragment's normalized SHA-256 is
`26f06947ef45e2f93a8621ac7d18c677c182aca2a2cbb0cd4503142253d9d9a0`.
[compile.jsonl](ground-browser-compile/compile.jsonl) retains each sample.

## Running GPU cost

All four visits ran sequentially inside **one shared `card.py 2` turn**:
Last light before, Last light after, modes after, modes before. Each uses a
fresh muted private Edge profile, a 1280 by 720 native-quality picture,
60 warm-up frames, 60 CPU samples, and 60 frames with asynchronous GPU
timestamps. The two controls differ only in the four terrain material WGSL
bodies; their game, host and command paths match within each pair.

| Scene | Before median GPU time | After median GPU time | Before range | After range |
| --- | ---: | ---: | ---: | ---: |
| Last light, Play | 5.456 ms | 3.296 ms | 5.346–5.921 ms | 2.780–10.072 ms |
| Ordinary layered web_ground_modes | 5.143 ms | 5.064 ms | 3.090–5.239 ms | 4.994–5.110 ms |

The modes visit presses the author's `L` button before warming up, waits for
the selected material pipelines, and checks both `resources.layered` and the
actual `ground_layer_fs` entry. Last light checks the Play page, composition
and actual material work. Every measured frame is complete; no GPU errors,
missing timestamp submissions or skipped timestamp slots were recorded.

This is one short pair per scene, not a universal frame-time speedup claim.
Last light advances normally, finishing at tick 178 before and 183 after.
A native CPU build overlapped part of the Last light visits, so the retained
CPU samples do not establish the loop change's CPU cost. No other GPU proof
from this slice ran during the card turn. System/driver caches were not
cleared. The results describe workstation Edge, not a physical phone.
[running.jsonl](ground-browser-compile/running.jsonl) retains payload hashes,
actual pipeline entries, visit facts and one sample per line. Its medians
average the two middle samples; the console harness prints the upper middle.

## Picture and readiness evidence

- All 40 DXIL/SPIR-V constants across the 20 generated terrain entries retain
  identical bytes; native factory bodies also remain unchanged.
- All 20 generated entries and 41 uniform declarations fit the existing CPU
  packets in `tools/web/ground-layout-test.py`.
- Ordinary/paged, plain/layered and full/baseline terrain modes pass all eight
  combinations, including actual colour and shadow entries.
- Both late-family arrival orders pass under full and baseline limits. Real
  asynchronous shadow completions are held: existing terrain keeps drawing,
  new terrain and its shadows arrive together, and the world and clock stay
  unchanged while redrawing.
- Seven textured native/Edge pictures match exactly: initial, retained, dig,
  retained dig, paint, retained paint and device recovery. This fixture uses
  four real colour/normal/height material sets, steep ground and holes.
- Last light's day, rain, dusk and night use freshly generated native
  snapshots on the rebased source and compare under full and baseline limits.
  The existing threshold stays one pixel in 1,000 beyond 6/255 per channel.

[payloads.jsonl](ground-browser-compile/payloads.jsonl) records native byte
hashes and generated WGSL hashes.
[proofs.jsonl](ground-browser-compile/proofs.jsonl) records picture and family
results. The whole root `blood check` passed on the rebased change. Full
verification remains pending CI.

The picture harness now reads the inspector's named `snapshotText` field,
since the observation message can follow it. The offscreen native terrain
reference also sets `fit_window`, matching the browser's viewport input.
The profiler captures asynchronous pipeline creation and lets preparation
settle before saving descriptors; its capture still substitutes fake
pipelines and submits no GPU work.

## Reproduce the focused comparisons

Use the pinned compiler and shader toolchain from `workspace.blood`.
Generate terrain shaders with `blood run tools/shaders/shaders.blood --
engine/ground`. Isolated compiler profiling uses the actual descriptors
captured by `tools/web/pipeline-profile.mjs`; run every timing through the
shared card runner.

For frame cost, invoke `tools/web/frame-cost.mjs DELIVERY OUTPUT 1280 720`
with `--play --require compose_fs,ground_layer_fs` for Last light, or
`--key L --require ground_` for the terrain mode fixture. Run each matched
before/after delivery sequentially in the same card turn.

The functional fixtures are `tools/web/ground-prove.mjs`, the terrain-mode
and late-terrain cases in `tools/web/phone-prove.mjs`, and
`tools/web/last-light-pictures.mjs`. Fresh Last light native snapshots are
required after any saved-world shape change. None of these picture checks
provides timing evidence.
