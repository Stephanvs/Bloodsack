# Ground contacts independent of search order

The bounds tree may change its shape when geometry changes or a cache is rebuilt. Its order
must not change the surface a body rests on. No author call changes in this repair.

## The retained witness

Seed 91517, terrain pattern 1, convex probe 179 in `terrain_grid_tests.blood` visits the same
triangles with identical folds under a flat spatial tree and the present geometry-sorted tree.
Both produce 18 candidate spots and six doubtful triangle groups. The inline limit of twelve
is therefore not the cause of this witness.

The old filter removed groups from last to first, testing against the spots that still existed.
A doubtful group could suppress another group, then disappear itself. Changing the tree changed
which group was tested first. The flat tree kept 12 spots and the other kept nine. Giving the
old filter an unlimited list still gives 12 and nine. The first repair tested every group against
the untouched candidate set and kept three spots in both trees. The safety follow-up below instead
allows only certain spots to suppress a group. All 18 spots in this witness are doubtful, so the
final rule retains all 18 in both trees before the ordinary patch reduction.

This changes motion, not only an internal count. The same hull, pose and velocity begins to
diverge at the first fixed step. Across 600 steps, the two legacy runs separate by as much as
1.2782512 metres, with a maximum velocity difference of 9.3480835 metres per second. The repaired
runs have identical contacts, poses and velocities for all 600 steps. No picture or sound device
is involved in this comparison.

## The repair and its bounds

First test every doubtful group against the original spots outside all doubtful ranges. Mark which ranges to remove,
then compact them in reverse range order. Thus an earlier decision cannot change a later test's
input, and doubtful groups cannot remove each other's entire support. If any certain spots exist,
they survive; otherwise no group is removed. Thus a nonempty candidate set stays nonempty at this
filter. This does not claim that every candidate set contains an upward normal. The usual twelve records stay on the stack; overflow allocates only when needed and is
fully processed. There is no first-arrival truncation. Scratch growth follows the already retained
candidate triangles, rather than the size of the complete world.

Next use the standard stable sort for ground spots, by depth and a total geometry/feature tie break, including signed
zero. The existing reducer still chooses a deepest patch and up to four widely spaced corners,
and still favours a valid previous wide patch for warm starting. Equal-depth decisions and the
single fallback corner now have the same answer for every traversal. Ordinary convex body pairs
keep their existing path. The stable sort uses stack index planes for up to 256 spots and index
scratch proportional to the candidate count above that. Inline filtering and ordering allocate
nothing in their focused checks. Tests cover six, twelve, seventeen and forty doubtful groups, and 25 candidate points
arriving in each cyclic reversed order; reduction keeps the deepest point and wide corners.
A scan skips sorting only if the entire set already has that canonical order. Sets of three still
sort when needed: the solver consumes point order even when reduction would keep every spot.

Across three terrain patterns, 720 rotated ball, capsule, box and hull probes compare the exact
ordered spots from geometry-sorted, flat-partitioned and reversed-child trees. A small heap on rough
ground compares poses, rotations and velocities for 360 steps. Small box and hull heaps also
continue identically for 240 steps after a snapshot.

## First repair: repeated release cost

These are historical measurements of the first, complete-set filter. The later support and sort
comparison is recorded separately below. Its different run conditions must not be mixed into these samples.

The baseline fixture is `cd59d17d9fdf42106594f04a575b498a4354c11be2550bacd66c8d6ed1e9187b`,
based on joined `c3665515a6c1b4f90db36fc847bcd2b6e4a06ebdb894f3a37eee5841558fa79f`.
The repair is `2339212f2c7d4c8be168f5dec18a09db7441e18b8c0e437216dfa1971cff1363`.
[Raw repeated runs and checks](ground-contact-order.json) retain both the final stable-sort data
and the superseded unstable-sort attempt; [the chart](ground-contact-order.html) shows the final data.
Both executables use Blood 0.0.30 release. Each fixture has 27 awake bodies on triangle ground,
256 warmup steps and 2,048 measured complete fixed steps per run. Four runs per version alternate
ABBA BAAB. These are observations on a shared computer, not frame-time guarantees.

| Fixture | Before median, microseconds | After median, microseconds | Before run range | After run range |
|---|---:|---:|---:|---:|
| Flat box heap | 38.90 | 35.55 | 23.6-41.3 | 33.8-36.4 |
| Rough box heap | 92.80 | 97.75 | 89.5-95.8 | 93.4-100.2 |
| Rough hull heap | 84.60 | 80.85 | 73.6-93.4 | 77.6-99.0 |

The ranges overlap. The median of run p95 values is 44.10/42.65 microseconds for flat boxes,
119.25/120.30 for rough boxes and 108.00/104.25 for hulls. No blanket speedup is claimed.
Recorded allocations are equal before/after: four for box runs and five for hull runs. This fixture's
allocation interval includes final ordering/report construction; it is not an allocation-free solver
claim. Focused filtering/ordering checks isolate their zero-allocation common path separately.

The existing `phys3_check.speed.main` adds larger complete workloads, on one thread. Four runs
per version use ABBA BAAB, with 180 steps for `fall`, 90 for `rain` and 240 for `ragdolls20`;
these cases have no warmup. Its watched stages measure the same solver in both versions.

| Workload | Bodies | Before median, ms | After median, ms | Before / after p95, ms | Before / after mean collision stage, ms |
|---|---:|---:|---:|---:|---:|
| Hill pile, `fall` | 1,000 | 1.8405 | 1.6625 | 2.9935 / 2.8870 | 0.4150 / 0.4430 |
| Falling crowd, `rain` | 5,000 | 12.4115 | 14.0475 | 19.9050 / 23.4355 | 4.1390 / 4.8365 |
| Jointed people, `ragdolls20` | 220 | 1.8800 | 1.8865 | 2.6665 / 2.7030 | 0.0910 / 0.0900 |

The 5,000-box case is measurably slower in these runs: before medians span 12.330-12.782 ms,
after 13.832-17.292 ms. Its median rises 13.2%, about 1.64 ms; its collision stage rises 16.9%.
This cost is retained for the real contact repair. No claim is made that every ground scene is
faster or that it meets a fixed frame deadline. These rough runs also end in different states,
so this is the full behavioural cost, not an isolated comparison of sorting algorithms.

## First repair: state and verification

The 27-body rough box/hull fixtures and the `fall`/`rain` workloads change their final digests.
The flat 27-body control and the 20-person jointed crowd keep identical digests before/after.
Every repeated run within a version ends identically. The retained raw-contact test changes its
expected 12/9 spots to 3/3 in the first repair and to 18/18 in the final safety rule. No stored digest or recording file in `phys3_check`, `soft_check`,
`walkers` or `last_light` needed replacement; this does not assert that every historical recording
has identical final poses under both engine versions. The changelog names that migration.

Final stable-sort source passes the whole-workspace `blood check` and all 373 tests of `phys3`
and `phys3_check`. The requested `soft_check`/`walkers` run passes 19 tests and `last_light` passes
12, including its stored crossing recording and replay checks. The built own tool's
`check --quick engine/phys3 examples/phys3_check` passes: compilation, 19 game tests, all six
games' input-only dependencies, all ten systems called, and no clock/counter in the engine package.

Three deliberate faults each fail at runtime rather than compiler refusal: restoring legacy
suppression reproduces the visible witness, dropping overflow leaves extra false contacts, and
omitting canonical ordering changes selected patch points. Each is restored byte for byte.
An initial unstable-sort implementation was rejected by the own-tool check and replaced with
the standard stable sort; the final focused/full checks and measurements use that repair.
No window, renderer or sound device was opened. Full verification remains for CI.

## Support and sliding safety follow-up

The original 720 probes and 10,000 additional sharp-ground probes produce no nonempty-to-empty
filter result, either under the complete-set or final conservative rule. They contain no direct
mutually suppressing pair. The extra terrain includes thin ridges, one peak, saw teeth, hole rims
and a diagonal ridge. Another 192 hull poses lie exactly on that diagonal edge; both tree layouts
give identical ordered contacts, no empty result and no loss of all upward contacts. Across the
10,912 probes, the largest doubtful set has sixteen groups, exercising the overflow path.

A constructed pair does demonstrate the logical danger: each group's normal justifies removing
the other, and the complete-set filter removes both upward contacts. The final rule retains both,
in either input order. A deliberate restoration of complete-set suppression fails that test at runtime.

Four hole-rim probes lose every positive-Y contact in both the final and original sequential
filters. Three centres lie over holes. Their surviving contacts are not upward; they are certain
side/underside contacts. The fourth centre is outside a hole. These
observations do not establish whether the pose ought to have upward support. They are retained as
limits of the narrow phase, rather than counted as repaired fall-throughs:

| Body centre X, Y, Z | Centre over hole | Raw / retained | Retained normal X, Y, Z |
|---|---|---|---|
| 41.010307, -0.13384311, 60.77248 | yes | 8 / 1 | 0.0350796, -0.17642029, 0.9836896 |
| 34.43536, 0.5547619, 50.211926 | yes | 15 / 1 | -0.0037253716, -0.01636068, -0.99985915 |
| 54.195496, 0.44551808, 57.719975 | no | 11 / 1 | -0.31926444, -0.9476657, 0 |
| 53.18049, 1.1391671, 49.962364 | yes | 7 / 1 | 0.019419566, -0.06594606, -0.99763423 |

The falling proof uses 200 awake balls, capsules, boxes and hulls, half on thin ridges and half on
peaks, for 1,800 fixed ticks (30 simulated seconds). No origin crosses the exact triangulated
height; the minimum origin clearance is 0.22166514 metres. This tests that finite fixture, not
every possible terrain or starting penetration.

The sliding comparison changes only the filter, keeping canonical ordering and the solver fixed.
It compares the sequential rule, the final conservative rule, and a reference graph rule that
retains the deepest group in every sink suppression cycle, ties by geometry. Each has 60 scenarios:
hull/box/capsule, flat/gently bent triangulated ground, sliding/rolling, and 0/15/30/45/72-degree
travel. Every scenario has 120 settling ticks then 600 observed ticks at an initial 4 m/s, zero
friction and no damping. Upright sliding isolates seam pushes; rolling starts angular motion.

All 60 measurement rows match exactly across the three rules. Upright sliders have zero hops
and zero unsupported ticks. Flat-ground projected-speed error is at most 2.3841858e-7 m/s.
Across rolling cases the same 22 upward-velocity events and 64 unsupported ticks occur in each
rule, including the initial angular launches of boxes/hulls. A hop is a new crossing above
0.2 m/s upward velocity; unsupported means no reported contact that tick. Maximum final speed
loss is 0.29446697 m/s and maximum transient loss is 0.33272505 m/s on the bent surface, identical
for all rules. This establishes no added snag in these cases, not a proof over all rough slopes.
The simpler conservative rule is retained; the reference graph is not part of the engine runtime.

One sort optimization was tried: scan adjacent spots and call the same stable sort only when an
inversion exists. Four interleaved release runs per version of the 5,000-box, 90-step workload
give the following observations, without warmup, on one thread:

| Rule / sort | Median of step medians, ms | Run-median range, ms | Median collision stage, ms |
|---|---:|---|---:|
| Original sequential filter | 25.5810 | 19.634-35.940 | 7.7735 |
| First complete-set repair | 20.8210 | 19.519-35.315 | 8.3490 |
| Conservative filter, always sort | 24.1860 | 21.668-25.368 | 8.2745 |
| Conservative filter, ordered scan | 18.5535 | 16.057-19.615 | 6.6520 |

The complete-set and both conservative versions have the same digest, 5152602069054363696,
and the same allocation counts: 2,262 total and 260 in the second half. The legacy digest is
567328564945624259, with 2,260/259 allocations. This particular box scene does not change state
under the safety addition. The final witness does. Unrelated solver-stage timings also vary on
this shared computer, so the whole observed decrease is not attributed to the scan, and the first
repair's earlier 13.2% cost is not declared erased. The scan is retained without further tuning.
[Raw audit, sliding, mutation and cost evidence](ground-contact-support.json) and
[the comparison chart](ground-contact-support.html) accompany this addition.

The final runtime covers all 379 tests of `phys3`/`phys3_check`: 377 passed the complete run;
the two failures were an older 3-contact witness expectation and the earlier measured base's missing
tile vocabulary entries. Both corrected fixtures pass their focused rechecks. No runtime bytes changed
after the complete run. The 19 soft/walker tests, all 12 Last Light tests and the own-built
`sack check --quick engine/phys3 examples/phys3_check` pass, including 19 game tests, six pure
games and all ten systems. Five deliberate runtime faults are detected and restored byte for byte.
Whole-workspace `blood check` passes; full verification remains pending CI.

Rebased onto joined `f257dc3a`, retaining its vocabulary list and only clarifying the 3D-page
reason. The physics runtime remains byte-identical. The root check and the vocabulary test affected
by that rebase pass again; the 379-test run was not repeated for an unchanged runtime.
