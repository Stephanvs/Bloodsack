# Why repeated street pictures differ

Status: cause isolated on the SDL default Direct3D 12 backend; not fixed.
The investigation used Blood 0.0.27 and baseline
`17d0feaa1844a9ebdd35cd2b6d2a0c009760b773fdca4f03caeec9287e919dd7`.
It was bounded to half an hour after the gathering work. All instrumentation
and shader experiments stayed in a separate scratch workspace. No production
shader, renderer or lighting algorithm was changed.

## First differing pass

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

## Shared cache update

In [shade_rays.slang](../../../engine/light/shaders/shade_rays.slang), lines
130-131 read eight lamp names from `reached` for the hashed world cell. Lines
164-165 write to that same shared buffer during the same dispatch. Several
pixels can address the same cell and slot. The snapshot is consistent for one
invocation's own subsequent calculation, but it can already contain another
invocation's writes. The stores also compete with each other.

Those names affect the reservoir's known-lamp weights and which lamp its ray
samples. Changing GPU invocation order can therefore change the raw shadow
estimate even with identical geometry, frame uniforms and random seeds. The
buffer is explicitly zeroed when created; the problem is its concurrent use,
not an uninitialised image target or a wall-clock input.

## Controlled experiment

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

## Why implementation stopped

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
