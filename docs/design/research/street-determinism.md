# Deterministic hints for ray shadows

Status: repaired on Blood 0.0.30, based on
`184e4e3b85a7f188a9a9bdd5eeeacf5778cfc8f5e137f98f8000bfab308c3297`.
The original diagnosis is retained below. This repair changes the hint cache;
the game's lighting API and the existing quality limits stay the same.
Samples, executable hashes and counts are in
[street-determinism.json](street-determinism.json).

## Ownership and merge

The ray pass reads only the previous picture's table. A carry pass first writes
an aged copy into a second table, with one writer per entry. Visible rays then
merge observations into that second table with unsigned atomic maximum. No ray
reads the table that rays write. The handles swap once, after every dispatch
piece has finished. The separate passes order the carry writes before the
atomic merge, including on the generated WebGPU path.

Each of 65,536 hashed world cells has eight slots. A word packs four importance
bits, four age bits and a 24-bit lamp name derived from its position. The
importance is a logarithmic bin of the observed light's luminance. Larger
importance wins, then fresher age, then larger lamp name. Maximum is commutative,
so invocation order cannot choose a different winner. Names are approximate
hints, not lamp indices; collisions only affect sampling preference. Moving
the camera or sorting lamps does not rename a stationary lamp.

A new observation has age fifteen. Each active ray picture decrements the
age, and an unrefreshed hint expires after fifteen such pictures. Paused ray
work does not age or swap the tables. The existing fresh-lamp path still
bypasses learned hints for four frames after a lamp moves, arrives or loses
its map, so a moving lamp need not wait for the next table to be learned.

The two full tables use 4 MiB in total, up from 2 MiB. They begin as two small
placeholders, are explicitly zeroed when expanded, and retain the original
eager preparation before the first unmapped lamp. A scene without active rays
does not run the carry or ray dispatch. This keeps the tested first-use
resource preparation contract.

## Repeated pictures

Each scene ran in two fresh processes, with 90 pictures at 384 by 256. The
checker now exposes the three retained shadow targets as well as its previous
fifteen targets. Each backend therefore compares 1,620 target hashes per scene.

| Scene | Direct3D 12 differences | SDL Vulkan differences |
| --- | ---: | ---: |
| street | 0 / 1,620 | 0 / 1,620 |
| doorway | 0 / 1,620 | 0 / 1,620 |
| cornell | 0 / 1,620 | 0 / 1,620 |
| columns | 0 / 1,620 | 0 / 1,620 |
| two_rooms | 0 / 1,620 | 0 / 1,620 |

The engine's own Vulkan backend also repeated `street` in two fresh processes
for 90 pictures, with 0 differences in 1,620 comparisons. This additional pair
ran through `card.py`, with `--backend native-vulkan`, SDL fallback disabled and
the actual driver checked against `platform.NATIVE_VULKAN`. The checker now
exposes that switch and lends `vulkan.Backend`; its shaders are the same repair
as in the five-scene runs. Across the two SDL backends and this native street
pair, 17,820 target comparisons match.

These are within-backend repeats, not a claim that different backends produce
identical pixels. The unchanged Blood 0.0.30 control reproduced 89 differing
street HDR hashes out of its 1,350 comparisons, starting at frame index one.
That positive control shows the repeated-picture check notices the defect.
The new D3D12 regression compares exact retained-shadow and HDR bytes for
all 90 street pictures from two fresh devices, rather than only hashes.

The retained-state test checks two distinct full-sized buffers and their
reversed handle pair on each of three pictures across provide scopes. Removing
the swap deliberately makes it fail on the second picture; restoring the swap
makes it pass again. The package run covered 70 tests: 69 passed initially;
the first-use test caught deferred allocation, which was restored to its
original eager position, and that test then passed. `examples/light_check`
passed all 71 tests, including the new exact-picture regression. The generated
WGSL package, `engine/wgpu`, passed all ten tests. No assertion
or acceptance limit was loosened.

## Quality and movement

The existing wall-noise, eight-lamp convergence, lamp-form, unmapped moving-lamp,
moving-occluder, arriving-post and thin-geometry checks pass. The `steady`
comparison also printed the same metrics for the joined control and repair:

| Scene | Flicker, both | Trails, both | Reference error, both |
| --- | ---: | ---: | ---: |
| columns | 0.0021 | 0.0778 | 2.1273% |
| drift | 0.0110 | 0.0439 | 7.5824% |
| standing | 0.0110 | 0.0000 | 6.7390% |

`steady` renders 112 pictures at 768 by 512, scores the last twelve at width
192, and compares each moving pose with a 40-picture stationary reference.
Inspection of the moving, settled and amplified-difference strips found no
new delayed-light shape in `drift`. These generic scenes can use mapped lamps;
the explicit unmapped moving-lamp test is the direct check of hint delay.

## Cost

Timing used `cost street --rests off`, at 2560 by 1440, under the shared GPU
lease. Each process warms 140 pictures, then measures five pictures with four
renderer repeats per sample. Each table entry below is the median of three
process results. On each backend the balanced order was control, repair,
repair, control, control, repair. The repaired shade timing includes the carry
pass as well as the ray pass.

| Backend | Control shade | Repaired shade | Change |
| --- | ---: | ---: | ---: |
| SDL Direct3D 12 | 0.2682 ms | 0.2726 ms | +1.64% |
| SDL Vulkan | 0.2803 ms | 0.2733 ms | -2.50% |

Both meet the agreed 3% shade-pass allowance. These measurements describe this
scene on one GPU; they do not establish whole-frame or other-device speed.
DXIL, SPIR-V and WGSL generation succeeded with no WGSL refusal. The CLI's
`--backend vulkan` selects SDL Vulkan. The separate `engine/vulkan` repeat
covers street only; it has no timing comparison here. Actual Metal and browser
execution remain unproven. Full verification is
pending CI; `verify.sh` was not run locally.

## Original diagnosis, Blood 0.0.27

The cause was first isolated on the SDL default Direct3D 12 backend.
The investigation used Blood 0.0.27 and baseline
`17d0feaa1844a9ebdd35cd2b6d2a0c009760b773fdca4f03caeec9287e919dd7`.
It was bounded to half an hour after the gathering work. All instrumentation
and shader experiments stayed in a separate scratch workspace. No production
shader, renderer or lighting algorithm was changed.

### First differing pass

Two fresh processes of the identical unmodified `light_check` executable ran
`marks street --frames 90`. Of 1,350 comparisons across the fifteen exposed
targets, 89 differed: HDR from frame index 1 onward. Geometry, motion, openness,
bounce and ambient matched in every frame. Index 0 is the first rendered frame.

A baseline-source diagnostic then copied HDR immediately after each writer,
and read those copies only after submission. On the second rendered frame,
opaque HDR matched; HDR after `light direct` did not. The frame-uniform bytes
at every writer matched. Sky, combine and through inherited the difference.

Copies immediately after the ray-shadow passes located the earlier source:
`light shade rays` already produced different `shade raw` and `shade reach`.
`light shade steady`, `light shade smooth` and `light direct` propagated it.
The exposed retained targets `shade held`, `shade lamps` and `shade shine`
also differed in each of the 89 later frames.

Some temporary textures reuse memory after their last reader. Reading them at
the end of the frame can therefore conceal an earlier difference: the plain
end-of-frame marks for `shade raw` matched even though its immediate copies
did not. The copies after each writer, not those late temporary marks, locate
the first differing pass.

### Shared cache update

In the original [shade_rays.slang](../../../engine/light/shaders/shade_rays.slang),
lines 130-131 read eight lamp names from `reached` for the hashed world cell.
Lines 164-165 wrote to that same shared buffer during the same dispatch. Several
pixels can address the same cell and slot. The snapshot is consistent for one
invocation's own subsequent calculation, but it can already contain another
invocation's writes. The stores also compete with each other.

Those names affect the reservoir's known-lamp weights and which lamp its ray
samples. Changing GPU invocation order can therefore change the raw shadow
estimate even with identical geometry, frame uniforms and random seeds. The
buffer is explicitly zeroed when created; the problem is its concurrent use,
not an uninitialised image target or a wall-clock input.

### Controlled experiment

The diagnostic compiled two versions of that one shader with the same Slang,
DXC, optimisation and precise floating-point options, and otherwise identical
source. One preserved the original updates. The other disabled only the two
`reached` update statements. Each executable then ran twice in fresh processes
for 90 frames, with 23 exposed target marks and immediate copies on the second
rendered frame.

| Diagnostic | Different exposed target comparisons | Different immediate target copies | Frame uniforms |
| --- | ---: | ---: | --- |
| Recompiled control | 356 of 2,070 | 13 of 14 | All equal |
| Shared hint writes disabled | 0 of 2,070 | 0 of 14 | All equal |

The control's 356 differences were the 89 later frames of `shade held`,
`shade lamps`, `shade shine` and HDR. This reproduces the defect after shader
recompilation and removes it when only cache updates are disabled. The disabled
updates are a diagnostic, not a proposed rendering mode or a production fix.
The table gives evidence on this backend and scene; it is not a proof for all
drivers, scenes or sizes.

### Why the first investigation stopped

A correct fix must give a dispatch stable prior hints and merge observations
deterministically, or give each cache entry one deterministic owner. Atomic
stores alone still leave readers observing schedule-dependent updates. Changing
ownership can alter cache size and sampling variance; disabling learning can
make rays less useful in rooms lit through openings. These need a deliberate
cache change and convergence measurements, beyond a small local repair.

The requested bounded investigation stops here. A future regression should
compare immediate raw ray-shadow outputs as well as retained shadows and HDR
across fresh processes. Existing depth, ambient and final-picture checks alone
do not sufficiently locate this failure. The same test should also cover the
native Vulkan path before claiming backend-independent determinism.

The original street PNGs and all pass copies, controls, compiler commands and
machine-readable comparisons are local artifacts under `.scratch/gather`.
The gathering improvements and their unchanged picture witnesses are described
in [gathering.md](gathering.md).
