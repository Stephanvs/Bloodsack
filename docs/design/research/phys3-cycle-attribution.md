# Where the phys3 cycle gap is

2 January 2027. Read/count-only follow-up to the
[retained heap and ragdoll comparison](phys3-heap-ragdoll.md).
No production solver algorithm, configuration or compiler pin changed.

**The factor is chiefly repeated contact work in the heap, and joint, rolling
and contact work in the crowd.** Narrow phase, solve and movement locate 91.3%
of the heap cycle gap and 89.8% of the crowd gap. The late heap does refresh
many contacts after small movement. This is not yet a proof that those refreshes
can be skipped without loss.

**Decision remains open.** The stage accounting passes the requested 80%
location threshold. The stronger request—causally assign at least 80% to
(a) identical work done slower, (b) extra work with demonstrated better quality,
or (c) work safely avoidable—is not established by these observations. In
particular, the two retained people have different dimensions, masses and joint
models. Nor does a stricter reuse policy by itself prove a better physical result.
It would be misleading to call all additional work quality, or all additional
queries waste. The evidence does not justify declaring (a)+(c) below one third.
Two bounded follow-up proposals are at the end; neither is implemented.

## Measurement and observer cost

Same frozen sources, 2,000 moving mixed shapes plus five boundaries, or 160
eleven-part people plus a floor. Same seeded starts, 240 steps at 1/60 s,
sleeping disabled. Ours uses the retained 1.7 m person; Bones requests its own
1.8 m person. This preserves the earlier workload and its comparison limitation.
Blood 0.0.30, Windows x86-64, release, one pinned core (affinity mask 65536),
`BLOOD_THREADS=1`. Both worlds remain alive. Four alternating 60-step blocks;
initial engine and scene order reverse in round two. All three rounds are kept.

Three separate diagnostic copies serve different purposes:

- **Stages:** thread-cycle counters at the six existing phys3 boundaries, and
  corresponding boundaries added to the frozen Bones copy. Process counters
  bookend complete blocks. Setup, final quality inspection, digest and JSON
  output stay outside those intervals.
- **Counts:** worker-owned integer counters and inspection after each step.
  Its elapsed times and cycles are not performance evidence.
- **Detail:** cycle intervals around solver components, with interval counts.
  This is an intrusive probe, not the primary cycle baseline.

Bones prepares its bodies, contacts and joints before `Solver.run`; impulse
writeback is in Solve; final poses and landing are in Move. Its gyroscopic
update and substep integration are inside `run` and therefore in Solve, just as
phys3's substep integration is. Its final tree synchronization and event/sleep
work are in Rest. Phys3 reports contacts before final landing, so that reporting
belongs to its Move interval. The stages identify pipeline work, not perfectly
identical implementations.

Every number in the additive table is an **arithmetic mean across all three
runs of cycles per step**. This makes its component sums additive; it is not the
median statistic in the earlier report. Other workers could run. Whole-step
cycle ranges, Mcycles/step: heap ours 27.73–37.39, Bones 14.52–17.32; crowd
ours 21.13–24.17, Bones 8.11–10.18. No precise small-gain conclusion follows.

Cycle-query calibration measured 32 blocks of 10,000 calls: median **1,032.5
cycles/query**, range 997–1,144, including loop overhead. A detail interval uses
two queries; its recorded interval contains approximately one query's cost.
For example, the heap's 2,000 per-shape intervals add about 4.13M query cycles
to the whole step. Raw detailed Move around 7M must not be reported as physics
cost: stage-only Move is 2.98M. The component table below subtracts one median
query cost per recorded interval, only as an estimate. It does not remove code
layout, cache or collector effects. **Do not add those corrected components to,
or subtract them from, the independent stage-only table.** No wall-time-to-cycle
conversion is used anywhere.

## Additive location of the difference

Mcycles per step, all three stage-only rounds. Positive differences cost ours more.
The letters describe the supported interpretation, not a fully measured causal
allocation: **a** execution overhead candidate; **b** a named additional accuracy
or behavior policy; **c?** potential exact skipping, not proven safe or beneficial.
Mixed rows cannot be assigned a single letter honestly.

| Pipeline work | Heap ours | Bones | Difference | Crowd ours | Bones | Difference | Supported classification |
|---|---:|---:|---:|---:|---:|---:|---|
| Broad phase and pair management | 1.995 | 1.272 | +0.723 | 2.043 | 1.595 | +0.448 | a/mixed: different neighbor counts, trees and ordering |
| Narrow phase and contact reuse | 11.379 | 7.173 | +4.206 | 2.163 | 1.796 | +0.367 | b: tighter reuse policy; a/c?: query/certificate overhead; contact populations differ |
| Body, contact and joint preparation | 3.538 | 2.667 | +0.871 | 2.147 | 1.129 | +1.019 | a/b/mixed: packing, dynamic arms, inertia and exact-tree preparation |
| Solve, forces and substep integration | 13.424 | 4.427 | +8.997 | 13.009 | 3.647 | +9.362 | b: finer loaded steps, exact joints, rolling; a: transport/unit-cost candidates |
| Final poses, geometry placement and CCD | 2.976 | 0.438 | +2.538 | 2.938 | 0.560 | +2.379 | b: full-shape/tree protection and momentum handling; a/mixed placement work |
| Rest and residual bookkeeping | 0.073 | 0.166 | −0.093 | 0.085 | 0.178 | −0.093 | mixed; Bones costs more here |
| Block work outside stage intervals | 0.007 | 0.007 | −0.001 | 0.006 | 0.005 | +0.000 | observation/loop overhead, rounded |
| **Whole step** | **33.392** | **16.150** | **+17.241** | **22.392** | **8.909** | **+13.483** | **100% located, not 100% causally classified** |

Narrow + Solve + Move sum to **15.741M / 17.241M = 91.3%** for the heap and
**12.108M / 13.483M = 89.8%** for the crowd. In individual rounds those shares
are 90.1–92.4% and 89.3–90.3%, respectively. The location survives the spread.
Rounding can change the last displayed digit of a sum.

## Actual work

Arithmetic mean count per step. A manifold is a patch of up to four normal
points; a normal-point solve pass is one active point processed in a biased or
relaxation pass. It excludes warm starts, tangential rows, bounce and joint rows.
Those distinctions matter when comparing units.

| Work per step | Heap ours | Bones | Crowd ours | Bones |
|---|---:|---:|---:|---:|
| Broad candidates reported | 2,116.6 | 1,372.7 | 6,009.9 | 3,273.8 |
| Persistent pair visits in narrow phase | 10,385.8 | 11,932.3 | 6,343.9 | 8,374.1 |
| Bounds rejects | 71.5 | 3,580.1 | 299.8 | 4,936.0 |
| Positive pairs carried | 2,201.5 | 2,771.3 | 252.0 | 57.8 |
| Empty pairs carried without refreshing | 4,168.3 | 0 | 2,238.8 | 0 |
| Full pair refresh attempts | 3,944.6 | 5,580.9 | 3,553.3 | 3,380.3 |
| Cached separating-axis rejects | 0 | 4,238.5 | 0 | 2,366.9 |
| Actual geometric pair queries | 3,580.5 | 1,342.5 | 2,948.8 | 1,013.4 |
| Carried manifolds | 2,201.5 | 2,771.3 | 252.0 | 57.8 |
| Newly rebuilt manifolds | 1,832.2 | 1,088.0 | 1,266.3 | 610.3 |
| Current manifolds | 4,033.7 | 3,859.3 | 1,518.3 | 668.1 |
| Current normal points | 5,929.6 | 5,659.0 | 1,615.1 | 732.3 |
| Contact batches, width 8 / 4 | 514.9 | 969.3 | 205.2 | 170.9 |
| Global substeps | 10.67 | 4 | 4 | 4 |
| Active manifold solve passes | 100,784.7 | 30,874.4 | 18,183.0 | 5,344.4 |
| Active normal-point solve passes | 147,955.1 | 45,271.8 | 19,344.0 | 5,858.5 |
| Padded normal-point lane passes | 296,047.7 | 72,116.0 | 23,925.6 | 6,394.1 |
| Body × substep integrations | 21,333.3 | 8,000 | 7,040 | 7,040 |
| Final body integrations | 2,000 | 2,000 | 1,760 | 1,760 |
| Soft joints / batches | 0 / 0 | 0 / 0 | 1,560 / 196 | 1,600 / 400 |
| Soft joint warm visits | 0 | 0 | 6,240 | 6,400 |
| Soft joint biased solves | 0 | 0 | 12,337 | 6,400 |
| Soft joint relaxation solves | 0 | 0 | 6,240 | 6,400 |
| Exact tree bodies / joints | 0 / 0 | 0 / 0 | 44 / 40 | 0 / 0 |
| Exact velocity solves / active constraint row passes | 0 / 0 | 0 / 0 | 19.91 / 3,117.7 | 0 / 0 |
| Free-body / joined-body CCD launches | 151.3 / 0 | 91.8 / 0 | 0 / 1,435.6 | 1,366.1 / 0 |
| Speculative miss checks / extra geometric queries | 2,276.1 / 9.6 | — | 1,950.6 / 0 | — |
| Emitted events | 153.5 | 0 | 107.0 | 0 |

Broad-candidate definitions are not identical: ours counts neighbors before
`consider_pair` filtering, Bones counts emitted candidates after `may_meet` and
duplicate suppression. They are found-work counts, not a comparable cost per
accepted pair. The narrow visit and geometric-query counts have separate,
explicit meanings. In ours a full refresh can fail its tighter bounds check
before geometry. In Bones a refresh can end at its cached axis.

All 240 per-step count records satisfy pair and manifold accounting identities:
ours visits = bounds rejects + positive carries + empty carries + refreshes;
Bones visits = bounds rejects + positive carries + refreshes, and refreshes =
axis rejects + geometric queries. Both: current manifolds = carried + rebuilt.

Useful normalization, with its limits:

| Unit cost, cycles | Heap ours | Bones | Crowd ours | Bones |
|---|---:|---:|---:|---:|
| Whole narrow stage / persistent pair visit | 1,096 | 601 | 341 | 214 |
| Whole preparation / final moving body | 1,769 | 1,334 | 1,220 | 641 |
| Whole solve stage / active normal-point pass | 90.7 | 97.8 | 672.5 | 622.6 |
| Isolated contact solve / active normal-point pass, probe-corrected estimate | 63.4 | 51.1 | 77.5 | 60.9 |
| Whole Move stage / final moving body | 1,488 | 219 | 1,669 | 318 |

The whole-solve denominator includes neither joints nor rolling, so the crowd's
672.5 cycles is not a contact-row microbenchmark. Preparation per body likewise
includes the different contact and joint populations. The isolated contact row
cost is a different, intrusive experiment; its excess also includes different
equations. Phys3 updates the arms of transmitted impulses to preserve angular
momentum and handles rotating ball normals; a normal-point pass is not the same
instruction sequence in the two packages.

For the heap, pricing each observed step at four global substeps leaves
**47,436.8** normal-point solve passes, close to Bones' **45,271.8**. The
additional observed **100,518.3** passes principally come from adaptive stepping,
not more bodies. This is counting on the observed trajectory, not a claim that
four steps would produce the same trajectory, loaded-stack quality or cost.

## SIMD and bytes

Compiled storage sizes below use `std.mem.size_of`, or the frozen Bones layout
constants. A contact row here means one manifold lane. Its storage includes room
for four normal points and tangential/twist data, not a single scalar constraint.

| Storage | Ours | Bones |
|---|---:|---:|
| Contact width | 8 | 4 |
| Prepared contact batch | 2,640 B | 1,216 B fields + 192 B shared impulses + 60 B lane metadata = 1,468 B |
| Prepared contact storage / allocated manifold lane | 330 B | 367 B |
| Per-point field payload / lane | 28 B | 28 B |
| Persistent manifold | 168 B | 176 B, plus 60 B Stand |
| Mutable body motion | 96 B | 48 B |
| Soft joint batch | 2,520 B / 8 lanes | 2,268 B / 4 lanes |
| Prepared contact storage in heap, average | 1.359 MB | 1.423 MB |
| Prepared contact storage in crowd, average | 0.542 MB | 0.251 MB |

These are **logical storage footprints touched by the implementation**, not
measured DRAM traffic. A solve reads only some fields and writes impulses/motion;
cache reuse, registers, scalar lane gathers and compiler spills decide actual
traffic. No hardware cache/memory counter was collected, so exact transferred
bytes per row cannot be claimed. Ours' `BunchNotes`/arms, and Bones' bounce arrays
and preparation temporaries, are separate from the compared contact block.
Both repeatedly gather/write two bodies. Wider SIMD does not halve this traffic.

Active manifold lane occupancy is about 97.9% versus 99.5% in the heap and
92.5% versus 97.7% in the crowd. Normal-point padding is more expensive: the
heap performs 2.00 padded point-lane operations per active normal point versus
1.59, and the crowd 1.24 versus 1.09. Lanes with fewer points follow the deepest
manifold in their batch. This is a candidate for (a), not evidence that changing
packing preserves dependency order or wins overall; the two earlier joint-row
experiments remain rejected.

## Does the late heap rebuild contacts that hardly moved?

**Yes, often late; not most refreshes over the full fall.** Ours carries a
positive contact while `Pair.room` remains above zero. It starts at 3 mm and
loses relative translation plus both bodies' conservative rotational surface
bounds at each step. Each carried manifold follows its bodies. An empty pair
can receive 30 mm of room. Bones permits translation below the smaller of 5 cm
and a quarter of inner radius, a 1° turn limit, and compatible speculative room.
Its kept arms remain in their original world directions. Those are different
accuracy policies, not interchangeable cache constants.

| Existing positive contacts refreshed, ours | Whole 240 steps | Last 60 steps |
|---|---:|---:|
| Refreshes per step | 1,808.9 | 492.5 |
| Last-step surface-motion bound ≤3 mm | 12.6% | **54.7%** |
| Last-step translation alone ≤3 mm | 33.7% | **80.3%** |

The late refreshes have a mean last-step surface bound of 7.53 mm. The small
last-step subset can still have exhausted its accumulated 3 mm room; translation
alone misses rotation. Late geometric queries are **1,298.9/step ours versus
147.8 Bones**, including empty-pair work. Thus the original suspicion identifies
a real late-work difference, but does not prove (c). Geometry, contact normals,
features and warm-start correctness need an exact validity certificate before
those rebuilds can be called safely skippable.

The whole heap's 3,580.5 versus 1,342.5 geometric queries also reflect Bones'
4,238.5 cached-axis rejects. Those do not all correspond to redundant positive
manifold rebuilds. The historical cached-axis experiment gave only about two
percent before the present GJK filter and was dropped; this audit does not
revive it as a demonstrated gain.

## What the solve probes distinguish

Mcycles/step, mean of three detailed runs, less one 1,032.5-cycle query per
interval. These estimates are not additive with the primary stage table.

| Component | Heap ours | Bones | Crowd ours | Bones | Interpretation |
|---|---:|---:|---:|---:|---|
| Contact solves | 9.383 | 2.313 | 1.499 | 0.357 | More passes and different per-pass equations; a/b/mixed |
| Soft joint passes, including placement | 0 | 0 | 3.950 | 2.500 | More biased passes and current-pose placement; a/b/mixed |
| Exact tree velocity solves | 0 | 0 | 2.126 | 0 | b: exact constrained trees and closing contact-opened joints |
| Exact tree position repair | 0 | 0 | 1.133 | 0 | b: arcs closed without changing speed |
| Rolling passes | 0.008 | In force update | 1.673 | In force update | b: pairwise reaction impulses; a: scalar execution candidate |
| Forces / gyroscopic update | 0.262 | 0.220 | 0.068 | 0.168 | Both engines do gyroscopic work, at different times/methods |
| Substep position integration | 0.068 | 0.214 | 0.028 | 0.186 | Different motion representation |
| Seam motion copies | 0.167 | Shared motion in run | 1.138 | Shared motion in run | a: execution/transport cost; safe fusion not proven |
| Full-tree CCD | 0.001 | Per-body landing | 0.512 | Per-body landing | b: stop a whole joined tree together |

The crowd spends about **3.26M** cycles in its exact velocity/position paths,
with just 40 exact joints. This is an explicit quality policy. The 1.67M rolling
path supplies equal-and-opposite pair torques limited by contact impulses;
Bones applies a carrying-load-derived angular drag in its force update. Omitting
that difference would falsely label the entire rolling path slow execution of
the same work. Conversely, scalar execution and repeated transport are not
automatically necessary for that quality.

For illustration only, price our active normal-point passes at Bones' corrected
unit rate. Of the isolated contact difference, about **5.25M heap / 0.82M crowd**
comes from the number of passes, and **1.82M / 0.32M** from the unit-rate excess.
This is the identity `(Wo-Wb)*Cb/Wb + Wo*(Co/Wo-Cb/Wb)`, not a controlled causal
experiment. Reversing the price changes the allocation. The latter term includes
additional conservation arithmetic, padding and data movement, so it cannot be
named entirely (a). Likewise, the crowd's 2.27× manifold count is not evidence
of superior quality from non-identical rigs.

## Work often incorrectly called ours-only

- **CCD:** Bones also sweeps fast bodies, first a core and then the whole shape.
  Its launch threshold uses translation versus inner radius. Ours includes turn
  in the motion bound and stops connected trees together. Similar crowd launch
  counts do not explain the whole Move gap; the timing confirms that.
- **Gyroscopic motion:** both do it. Bones performs a Newton step during force
  updates; ours prepares and lands slender/free bodies with its momentum policy.
- **Stable order:** both order pairs/colors. Ours additionally promises identical
  state across thread counts. The earlier reference checks only established
  repeatability within a width. Ordering cannot all be charged as ours-only.
- **Events:** ours emits about 153 heap / 107 crowd events per step; Bones emits
  none because its bodies did not opt in. Phys3's report scan is in Move.
  This is real extra API behavior, but its independent cycle cost was not isolated.
- **Digest/serialization:** neither is inside the step/block timing interval.
  They contribute **zero** to this measured gap.
- **Sleeping:** disabled in both retained starts. Enabling it is a useful game
  setting, but not a fair way to re-label the retained awake baseline.

## Settings and bounded next work

These settings already exist. No timing here establishes their counterfactual
speed or preserves their quality after changing them.

| Setting | What it buys | What is given up |
|---|---|---|
| `most_substeps = substeps` | Disables load-driven finer stepping; heap has 100,518 observed extra normal-point passes/step beyond four global steps | Loaded stacks' stiffness and resistance to sinking |
| Lower `exact_joints`, possibly 0 for crowds | Moves eligible people to soft joints; current exact solve/repair estimate is 3.26M cycles/step | Tight joint closure; long chains, cranes, motors, slides and welds remain exact |
| Lower collider `rolling` | Fewer/cheaper rolling constraints where that effect is intentionally reduced | Rolling resistance and reaction torque behavior |
| `continuous = false` | Skips continuous stopping | Fast or spinning thin bodies and joined trees can cross walls |
| `sleeping = true` | Stops solving resting bodies and their retained contacts | They react through the documented sleep/wake policy; not the awake comparison |

No safe-skipping saving is demonstrated by this audit. **Do not conclude that
(a)+(c) is below one third and the remaining gap is all quality.** The
classification uncertainty is larger than that decision margin. Two concrete
proposals for agreement, with upper bounds rather than promised gains:

1. **Heap: prove a cheaper exact contact-validity/separation decision.** Investigate
   the late positive refreshes separately from empty/cached-axis queries, keeping
   the existing contacts and archives. The entire measured narrow gap is 4.21M
   cycles/step (12.6% of ours); this is an optimistic ceiling, **0–4.21M**, not a
   prediction. The small-motion positive refresh subset is only part of it and
   the prior cached-axis result is adverse evidence. A wider carry constant alone
   would change accuracy policy and is not the proposed safe optimization.
2. **Crowd: keep the pairwise rolling equations and evaluate their execution cost.**
   The scalar rolling path is about 1.67M cycles/step, an optimistic ceiling of
   **0–1.67M** (7.5% of the stage-only ours total). Packing independent rolling
   rows or reducing unchanged gathers could address (a); no saving or safe order
   equivalence has been demonstrated. Exact-tree work and its quality remain
   a separate policy decision. The rejected inactive-joint and uniform-joint
   experiments are not repeated.

Neither proposal is started. Any follow-up must agree on the lever and quality
oracle first; the observational table does not supply that approval.

## Reproduce and inspect

Prepare **three fresh fixtures** with `tools/physics/prepare.py` and the retained
local reference packages, then instrument them once:

```sh
python tools/physics/attribute.py STAGE_FIXTURE
python tools/physics/attribute.py COUNT_FIXTURE --counts
python tools/physics/attribute.py DETAIL_FIXTURE --detail
```

Build `duel.main --release` to a separate named executable in each fixture.
Use `measure.py --fixture FIXTURE --executable NAME --mode one --rounds 3` for
stages and detail; one round suffices for deterministic counting. Use the shared
`card.py 3 --` runner for timed sets. The tool changes only the prepared copy.
It asserts expected source fragments and is intentionally not idempotent.
Detailed diagnostics propagate a thread-safe counter service through the local
call graph; that service and those manifest changes are never applied to engine
source. Build the calibration template as `duel.counter.main` in a fixture and
pin it to the same core.

```sh
python tools/physics/calibrate.py --fixture STAGE_FIXTURE --mask 65536 --out counter-cost.json
```

Use the actual mask from the stage receipt on another machine.

```sh
python tools/physics/summarize_cost.py --stages stages.json --counts counts.json --detail detail.json --calibration counter-cost.json --out summary.json
```

Raw [stages](phys3-cycle-attribution/stages.json),
[counts](phys3-cycle-attribution/counts.json),
[detail](phys3-cycle-attribution/detail.json),
[query calibration](phys3-cycle-attribution/counter-cost.json), and
[derived summary and counter schema](phys3-cycle-attribution/summary.json).
Each physics receipt records executable and source fingerprints.

All stage/count/detail runs have identical final body positions in each engine,
also matching the original uninstrumented one-core baseline; ours also has
identical body pose/velocity/spin digests. This is an observation
check, not a new complete saved-state comparison. Complete archive comparisons
for the two earlier rejected experiments are in the preceding report. The 49
production phys3 Blood files and their file set were rechecked against the frozen
baseline and [remain byte-identical](phys3-cycle-attribution/production-source-identity.json).
No full repository verification was run;
whole-repository CI and cross-machine cycle measurements remain pending.
