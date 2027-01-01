# Gathering a large scene

These measurements used Blood 0.0.27. Gathering keeps its packing scratch, view-step
buffers, far-shadow tracking and upload bookkeeping between pictures. The
author API and the visibility algorithm are unchanged. No per-instance or
visibility cache was retained.

## Method

The baseline is `17d0feaa1844a9ebdd35cd2b6d2a0c009760b773fdca4f03caeec9287e919dd7`.
An optimized native program prepares one view through the complete Native
rendering stack, Dynamic Low and Outdoors Low. Actual graphics backends are
used: the SDL default selected Direct3D 12, and native Vulkan forbids fallback.
The programs run without a window or sound. Each timing run holds the shared
GPU scheduler lease.

Two renderer worlds alternate baseline/current order after 120 warm pairs,
ten seconds per case. One sample brackets only `World.gather`, including CPU
packing and recorded uploads. Command submission, waiting, view preparation
and later drawing passes are outside the bracket. Waiting between pairs
prevents unbounded GPU queues. These are CPU gather measurements, not frame
times or GPU timings. All grid instances are visible. The moving case changes
a tenth of their transforms and all 64 point strengths; one sun makes 65 lights.
Last light uses its actual 36-instance scene and two lights.

The author column rebuilds the draw list with ordinary `scene.model` calls and
precomputed transforms, with warm capacity. It excludes game logic, transform
authoring, physics and UI, and is paid before gathering. The machine is shared;
compare the alternating paired columns, not unrelated absolute runs.

## Real backend timings

These paired timings measured the first retained-storage build,
`bcf55aa66210824affa52fdde1248e1c624c5fc4d8d815b1f03451259e97ab4e`.
The baseline gather methods are copied verbatim beside the changed methods;
both use the same backend implementation. The later capability and submission
storage fixes have separate allocation evidence below; no timing gain is
attributed to them.

| Backend | Instances | Case | Author | Before gather | After gather | Pairs |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| SDL | 36 | still | 0.00116 ms | 0.02260 ms | 0.02136 ms | 35,195 |
| SDL | 36 | tenth moving | 0.00164 ms | 0.02613 ms | 0.02465 ms | 33,839 |
| SDL | 1,000 | still | 0.02440 ms | 0.14634 ms | 0.13063 ms | 16,954 |
| SDL | 1,000 | tenth moving | 0.02364 ms | 0.14169 ms | 0.12732 ms | 17,149 |
| SDL | 10,000 | still | 0.22923 ms | 1.14174 ms | 1.04040 ms | 3,350 |
| SDL | 10,000 | tenth moving | 0.25529 ms | 1.19944 ms | 1.08962 ms | 3,180 |
| Vulkan | 36 | still | 0.00129 ms | 0.01572 ms | 0.01431 ms | 49,537 |
| Vulkan | 36 | tenth moving | 0.00143 ms | 0.01564 ms | 0.01434 ms | 56,002 |
| Vulkan | 1,000 | still | 0.03008 ms | 0.15200 ms | 0.13712 ms | 17,878 |
| Vulkan | 1,000 | tenth moving | 0.03113 ms | 0.15113 ms | 0.13682 ms | 18,800 |
| Vulkan | 10,000 | still | 0.47734 ms | 1.87402 ms | 1.73083 ms | 1,951 |
| Vulkan | 10,000 | tenth moving | 0.34214 ms | 1.56855 ms | 1.49879 ms | 2,419 |

The real unmodified 10,000 moving profile was about 1.05 ms on SDL and 1.06 ms
on Vulkan, already inside the 1.5 ms SDL goal. On SDL, placement cost about
0.505 ms, lights/body matching 0.103 ms, near visibility 0.283 ms, far tracking
0.094 ms and transfers 0.085 ms. Still gathering remains above the original
0.5 ms goal. Changed-range uploads are not justified by this profile.

A simulator-only profile gave 5.70 ms for moving gathering, of which about
4.47 ms was serializing and copying bytes. This is not a player cost. A separate
small change writes word/float bits directly and uses bulk byte copies, keeping
padding intact. It also reuses and retires staging mappings rather than growing
their table every frame.

## Warm allocations

The original real paths made 11 allocations on SDL and 17 on Vulkan per warm
gather. Retained packing, borrowed look enumeration, paired chosen-step buffers
and far tracking remove the renderer allocations. Vulkan also retains upload
targets and bounded copy ranges. Its final barrier must return the cleared
buffer-write vector to the command list: dropping it caused one allocation in
the next recording. Lamp matching reads immutable blocking capability once.

Final real-backend allocation verification uses 2,048 warm pairs followed by
one second per case. It covers 36, 1,000 and 10,000 instances, both still and a
tenth moving, plus a still 10,000-instance world with a walking and turning
camera. All fourteen cases recorded exactly zero warm gather allocations.
The earlier 120-pair run saw one later capacity growth among 17,149 samples of
1,000 moving instances. Zero describes warmed stable capacity, not loading,
resizing or adding new objects. No performance-goal claim uses the shorter
allocation verification run.

## Decision on further reuse

A compact per-instance experiment compared complete author records and kept
packed transforms and bounds while visibility followed the camera. The first
walking-camera result regressed from 0.904 to 1.275 ms. One correction settled
both packed buffers and removed repeated finite checks; its busy-machine paired
walking result was 2.548 to 2.343 ms and its moving result did not improve.
That was not clear enough evidence to retain the extra state. The experiment
and its tests were removed. The ordinary placement path remains.

## Correctness and limits

The GPU package passed all 49 tests. Complete render and Vulkan package runs
had no failures or refusals; native GPU opt-in and target-specific tests were
skipped. Focused upload overlap, range bounds and submission storage checks
cover the final cleanup. Allocation regressions fail when the old copies,
per-frame view/far storage, upload tracking or dropped submission storage are
deliberately restored. Integer and float bit patterns include NaN and negative
zero. Full repository verification remains pending CI.

Last light's 60-frame night PNG is byte-identical to the joined baseline,
SHA-256 `ac678f8edda50d23572d5d88c72b6f7408e6b9f592bc94a54949f49f7b3e9a2d`.
Its game source was unchanged. At 90 frames, doorway, cornell, columns and
two_rooms are byte-identical too. Street is not byte-stable even between two
runs of the unchanged baseline executable: its original hash begins `bd4503af`
and the repeat `2892c870`. The initial before/after street comparison changed
9,394 of 705,600 pixels, mean absolute RGB error 0.00473 of 255, maximum 14,
in the top half. This pre-existing nondeterminism needs its own pass-level
investigation; strict street byte equality is not claimed. The follow-up
[isolated GPU invocation order in the ray-shadow hint cache](street-determinism.md).

Raw profiles, comparison source and pictures are local handoff artifacts under
`.scratch/gather`. No ground, Frame pipeline function, website or art changed.
