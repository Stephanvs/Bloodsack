# Heaps and ragdolls in phys3

Measurement record, 2 January 2027. The baseline below was written before any solver change.

## Source and method

Engine source: `f2709ef34d502fae4db185bfa0367c1b2ac1d886afe1d96c1761a3d09aef3c13`, Blood **0.0.30**, release build on Windows x86-64.
The retained Bones comparison harness supplies the original mixed heap and seeded column
of people. It was rebuilt with the current compiler and current `phys3`/`sack` sources.
The newer repository speed fixtures have different starts; their milliseconds must not
be substituted into this comparison. The old Linux ratios in `SOLVER.md` are historical,
not direct comparisons with these Windows wall times.

Each scene has 240 steps at 1/60 s, sleeping disabled. Both engine worlds remain alive.
Four 60-step blocks alternate engines, AB then BA; the initial order and scene order
reverse in round two. There are three rounds. One-thread runs use one pinned physical
core and `BLOOD_THREADS=1`. The later section records the all-thread quiet window
and its one repeat.

A benchmark-only Windows service samples process and owner-thread cycles and CPU time
around each complete block. Setup, serialization and quality inspection are outside
those intervals. Counters do not enter either solver. CPU time comes from Windows
100-nanosecond units and has scheduler accounting granularity; cycles are the primary
one-core comparison. Other work was active, so wall time includes interruptions and
cycles can still change with cache/memory contention. Neither is a hard frame deadline.

“Fastest” below is the smallest of the three run medians, not the fastest individual
step. The other entries are medians across the three complete runs. CPU time and cycle
cost divide the sum of block counters by 240; no setup-control subtraction is needed.

## One-core baseline before changes

| Scene | Engine | Median step, ms | Fastest run, ms | Process Mcycles/step | Owner Mcycles/step | CPU ms/step |
|---|---|---:|---:|---:|---:|---:|
| 2,000 mixed bodies | ours | 10.013 | 9.749 | 33.394 | 33.391 | 10.156 |
| 2,000 mixed bodies | bones | 4.294 | 4.193 | 15.622 | 15.622 | 4.362 |
| 160 ragdolls | ours | 7.329 | 6.601 | 27.439 | 27.439 | 7.812 |
| 160 ragdolls | bones | 2.883 | 2.640 | 12.256 | 12.256 | 3.385 |

Paired cycle ratios use each round’s two engines before taking the median:

- heap: **2.138 times** Bones; round range 2.041 to 2.309.
- dolls: **2.288 times** Bones; round range 2.071 to 2.399.

The requested targets are 1.3 times for the heap and 1.5 times for the ragdolls.
They are not reached by this baseline.

## Observed stages

These are **wall-time stage means**, then the median of each stage across runs.
They include preemption and are not CPU-cycle attribution. Component medians need
not add to any one whole-run mean, and means need not equal the median step above.

| Scene | Pairs | Narrow phase | Preparation | Solve/substeps | Movement/wall protection | Rest/events |
|---|---:|---:|---:|---:|---:|---:|
| heap | 0.770 ms | 4.603 ms | 1.844 ms | 6.226 ms | 1.735 ms | 0.031 ms |
| dolls | 0.994 ms | 1.060 ms | 1.466 ms | 6.445 ms | 1.423 ms | 0.034 ms |

Solve/substeps is the largest observed stage in both scenes. It is the first place
to investigate. A candidate is judged by whole-step one-core cycles, not a reduced
phase wall time. The previous crowd-joint scheduling prototype, packed vertex search
and cached-axis experiments in `SOLVER.md` remain negative evidence; they are not
automatically retried.

## Baseline quality and limits

The heap has 2,000 moving shapes and five fixed boundaries; the crowd has 1,760
moving limbs and one fixed floor. The retained crowd builders use the two engines’
own eleven-part people: ours is 1.7 m and the reference asks for 1.8 m. Their masses,
joint models and stabilization differ too. This is the retained workload comparison,
not a claim of equivalent physical quality or a universal engine speed ratio.

Separate per-step inspection on the identical starts records a **212.52654 mm**
maximum ragdoll joint gap over the first four seconds. The heap has no joints.
No moving body is below the floor in either engine’s final state. The current
engine's body pose/velocity/spin digest matches across all rounds and the earlier busy
one/all-thread controls. Those controls establish state equality only; their
run-by-run timings are excluded from this baseline.

Cross-machine execution and complete regression verification remain pending.
The 200-body ground protection, stack duration and ragdoll-gap checks must pass
again for any accepted solver change. No solver source has changed at this stage.

Retained reference tree fingerprint: `852c408ee9d0405e7f0192bbb89cf9c09426c82c1e363c5613c4a3876eb555a8`.
It identifies the local retained snapshot, not today’s Bones HEAD. The exact input
file fingerprints and executable hash are retained below.

[Raw one-core blocks and steps](phys3-heap-ragdoll/baseline-one.json),
[quality receipt](phys3-heap-ragdoll/baseline-quality.json),
[input fingerprints](phys3-heap-ragdoll/input-fingerprints.json).

## Reproduce the comparison

The runner is Windows-only because it uses Windows process/thread counters.
Supply a local reference folder containing the retained `phys`, `geo`, `par`,
`kept` and `sorting` packages. It downloads nothing and changes no reference
source. Compare the resulting reference fingerprint before comparing numbers.

```sh
python tools/physics/prepare.py --reference PATH_TO_RETAINED_BONES_PACKAGES
python tools/physics/measure.py --mode one --out .scratch/phys3-baseline-one.json
python tools/physics/measure.py --mode all --out .scratch/phys3-baseline-all.json
```

Run the all-thread command in an agreed quiet window, through the shared
measurement runner when using one. Preparation builds the current compiler pin
in release mode in an isolated `.scratch` workspace. Measurement reuses that
binary and records its frozen source revision and executable checksum; changing
the main checkout later does not change it. The comparison has a 450-second
overall deadline and terminates its own child if that deadline is reached.

## Attempt 1: inactive joint rows, discarded

The first candidate returned the known zero result of a wholly inactive limit
row before calculating its speed, spring and division. It still removed the
cached impulse through the same tensor/axis arithmetic. No substep count,
stiffness, joint order or thread scheduling changed.

Three one-core rounds place the candidate between two frozen-baseline runs,
reversing the order in round two. Every run still alternates ours and the
reference in 60-step blocks. Gain compares candidate whole-step cycles with
the geometric mean of its baseline bookends. Bookend drift is their absolute
log ratio as a percentage; the table gives medians across the three rounds.

| Workload | Whole-step cycle gain | Bookend drift | Decision |
|---|---:|---:|---|
| 2,000 mixed bodies | +0.65% | 5.52% | No demonstrated gain |
| 160 ragdolls | -10.67% | 3.60% | Slower; discard |

All three ragdoll rounds were slower. Final body digests and poses match
the frozen source in all rounds. Separate per-step inspection retains the exact
212.52654 mm peak joint gap, with no final body below the floor. The new inactive-row regression passes and a
deliberately omitted cached-impulse removal fails its assertion. That test is
retained; the branch in the solver is removed. This is the first consecutive
attempt below the required five-percent gain.

`Space.digest()` hashes body poses, velocities and spin. It does not cover
cached contact/joint impulses. The initial label describing it as a complete
solver-state comparison was too broad; complete archive checks are separate
and required before accepting a solver change.

[Raw candidate/bookend blocks and complete-step counters](phys3-heap-ragdoll/attempt-inactive.json).

## Attempt 2: uniform joint batches, discarded

The second candidate kept hinge and non-hinge joints in separate eight-wide
batches within the existing independent colours. A uniform hinge batch skipped
the unused three-axis friction inverse and solve; a non-hinge batch skipped
hinge friction. The same zero-impulse tensor operations were retained. No
colour dependency, thread schedule, stiffness or substep count changed.
The independent scalar oracle was expanded to uniform and mixed full/partial
batches and passed all eight test seeds.

The same three reversed-order, candidate-between-bookends rounds give:

| Workload | Whole-step cycle gain | Bookend drift | Decision |
|---|---:|---:|---|
| 2,000 mixed bodies | +7.05% | 14.47% | No demonstrated gain; joint code is unused here |
| 160 ragdolls | +1.90% | 2.82% | Below five percent and within drift; discard |

The crowd gains by round are +5.05%, -5.10% and +1.90%. Final body digests and
poses match in all comparison runs. This is the second consecutive attempt
below the required gain on its intended workload. Stop optimization here.
Both trial solver edits are removed; the production solver remains byte-identical
to the joined baseline. The broader scalar oracle is retained.

[Raw second-trial counters](phys3-heap-ragdoll/attempt-uniform.json) and
[exact rejected source diff and hashes](phys3-heap-ragdoll/trial-uniform-source.json).

## Complete saved-state comparison

The archive witness writes `Space.to_bytes()` after each step, including bodies,
shapes, contacts, joint impulses, sleep and pending state. The Python reader
compares every byte and keeps only one pair of archives at a time; it writes no
archive files. This is distinct from the body-only digest used during timing.

```sh
python tools/physics/build_archives.py BASE_FIXTURE CANDIDATE_FIXTURE
python tools/physics/archives.py --base BASE_FIXTURE --candidate CANDIDATE_FIXTURE --widths 1,2,3,all --out .scratch/archive-check.json
```

Archive executables are built separately from the already frozen performance
executables, without copying or changing either fixture's solver sources.
The completed results and release proof counts are recorded below.

The retained input metadata originally used Windows path separators. The initial
slash-only tree grouping was empty; keys and aggregate fingerprints are corrected
and the original values retained in the raw report. Timing/counter samples are unchanged.

## All-thread baseline and one repeat

The coordinator held its next verification round while these runs used the shared
measurement runner. Other workers could still compile. Each set has three rounds,
32 available logical threads and the same 60-step interleaving as the one-core run.
The actual measured sets took 9.2 and 11.4 seconds, excluding the runner queue wait.

The first set exceeded the agreed 15% threshold: heap run-median wall spread was
48.04%, while its cycle spread was 14.09%. One complete repeat was requested and
performed. The repeat still has 36.23% heap wall spread, and crowd spreads of 30.16%
in wall time and 28.23% in cycles. Both sets are retained; no further repeat or
selection of a favourable set is used. These are noisy baseline observations.

Spread is `100 * (maximum / minimum - 1)` across the three run medians or cycle costs.
CPU milliseconds are Windows process accounting, not critical-path elapsed time.

| Set | Scene | Engine | Median wall, ms | Fastest run, ms | Mcycles/step | CPU ms/step | Wall spread | Cycle spread |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | heap | ours | 3.049 | 2.816 | 53.671 | 15.169 | 48.04% | 14.09% |
| 1 | heap | bones | 1.804 | 1.730 | 38.479 | 11.393 | 14.50% | 11.89% |
| 1 | dolls | ours | 5.527 | 5.353 | 44.951 | 13.411 | 9.53% | 8.56% |
| 1 | dolls | bones | 1.404 | 1.376 | 29.456 | 10.547 | 2.58% | 4.45% |
| 2 | heap | ours | 4.586 | 3.528 | 63.947 | 16.992 | 36.23% | 13.35% |
| 2 | heap | bones | 2.295 | 2.028 | 45.081 | 10.026 | 14.68% | 10.71% |
| 2 | dolls | ours | 7.398 | 6.238 | 56.965 | 16.146 | 30.16% | 28.23% |
| 2 | dolls | bones | 1.673 | 1.536 | 34.124 | 8.919 | 22.70% | 14.15% |

[First all-thread set](phys3-heap-ragdoll/baseline-all-1.json) and
[one requested repeat](phys3-heap-ragdoll/baseline-all-2.json).

## Verification and disposition

- Release `phys3`: **302/302** tests pass; no failures, skips or refusals.
- Release `phys3_check`: **78/78** tests pass, including ground, stacks and threads;
  no failures, skips or refusals.
- The first discarded trial matches the frozen serial archive after each of 240
  heap and crowd steps. The second matches on 1, 2, 3 and 32 threads.
- In total, **2,400 complete saved-state pairs**,
  **5,665,080,140 bytes**, compare exactly.
  This includes contacts and joint impulses, not just body digests.
- Peak ragdoll stretch remains **212.52654 mm** on the retained 240-step start.
- All **49** non-test/non-benchmark `phys3` source files match the joined baseline
  byte for byte. No runtime optimization or recording change is retained.

[First trial archives](phys3-heap-ragdoll/archives-inactive.json),
[second trial archives](phys3-heap-ragdoll/archives-uniform.json) and
[complete production source identity](phys3-heap-ragdoll/production-source-identity.json).

The speed targets remain unmet. Two consecutive attempts on the intended crowd
workload failed to demonstrate a five-percent cycle gain, so optimization stopped
as requested. Cross-machine execution and whole-repository verification remain for CI.
The separate [cycle/work account](phys3-cycle-attribution.md) locates the gap and
records the limits of assigning it to quality or avoidable work. It changes no
solver algorithm.
