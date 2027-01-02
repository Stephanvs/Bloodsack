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
old filter an unlimited list still gives 12 and nine; testing every group against the untouched
candidate set gives the same three spots for both trees.

This changes motion, not only an internal count. The same hull, pose and velocity begins to
diverge at the first fixed step. Across 600 steps, the two legacy runs separate by as much as
1.2782512 metres, with a maximum velocity difference of 9.3480835 metres per second. The repaired
runs have identical contacts, poses and velocities for all 600 steps. No picture or sound device
is involved in this comparison.

## The repair and its bounds

First test every doubtful group against the complete candidate set. Mark which ranges to remove,
then compact them in reverse range order. Thus an earlier decision cannot change a later test's
input. The usual twelve records stay on the stack; overflow allocates only when needed and is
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

Across three terrain patterns, 720 rotated ball, capsule, box and hull probes compare the exact
ordered spots from geometry-sorted, flat-partitioned and reversed-child trees. A small heap on rough
ground compares poses, rotations and velocities for 360 steps. Small box and hull heaps also
continue identically for 240 steps after a snapshot.

## Repeated release cost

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

## State and verification

The 27-body rough box/hull fixtures and the `fall`/`rain` workloads change their final digests.
The flat 27-body control and the 20-person jointed crowd keep identical digests before/after.
Every repeated run within a version ends identically. The retained raw-contact test changes its
expected 12/9 spots to 3/3. No stored digest or recording file in `phys3_check`, `soft_check`,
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
