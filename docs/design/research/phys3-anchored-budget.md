# Anchored contact budget: count gate failed, no behavior change

2027-01-02. Count-only follow-up on `021ae2361e3325e81de5a5b7411c9701e19e9fdcdbeafdd367f86a769c516b9a`, after the selected finer-step policy and bit-exact reporting shortcut. Blood 0.0.30, Windows x64, Ryzen 9 5950X; single-thread physical runs, at most two independent jobs. No timing is used or claimed. No production narrow-phase code or saved format changed.

## Decision

**Stop at the census.** The coordinator allowed implementation only if an anchored 3 mm budget removed at least 30% of geometric queries in the late heap2000 and 10% over the full heap1000 run. It removes only **4.76% and 1.84% net**, respectively, in the shadow schedule. Even ignoring every added query gives only **15.40% and 5.85%**. Thus both gates fail without depending on the exact accounting of shadow expirations. No anchored-reuse implementation or full quality rerun follows.

The already accepted changes remain: 4.5/15 mm thresholds with cap1,024 ([policy, matrix and counts](phys3-finer-steps.md)); and the bit-exact final report shortcut ([state proof and skipped scans](phys3-last-stage.md)). Clocks are deferred until the coordinator announces a quiet machine.

## What the code does today

`contacts.blood` subtracts each step's relative COM translation and both bodies' conservative rotational surface travel from `Pair.room`. Positive contacts start with 3 mm; the room is cumulative path length. There is no pose from the last refresh. A body trembling to and fro can consume this budget while staying near one place.

However, `carried` also advances arms and first-order gaps incrementally. Replacing the budget alone could permit unbounded integration of geometric/rounding drift through repeated small loops. An implementation would need immutable refresh geometry and reconstruction from it, while keeping evolving impulses and load history separately. It would change trajectories even with the same 3 mm allowance; the earlier bit-exact reporting result does not transfer to this policy.

The earlier 80.3% figure was translation in the **last step** of late positive refreshes. Including last-step rotation made it 54.7%, and neither fraction included cumulative motion. Geometric queries also include many empty pairs. These distinctions explain why that histogram was not a saving estimate.

## Counted results

Each heap and the crowd runs 240 steps; late means its last 60. Rain runs180, tower20 runs1,200. The wall has476 half-metre-high bricks in four staggered layers, sleeping disabled, 300 settling steps followed by240 measured steps. It stays awake with peak speed 0.000000943 m/s and already performs zero geometric queries in that measured window.

Geometry means actual initial narrow pair queries, with the same definition as the retained attribution report, excluding speculative rechecks and CCD. The observer retains a shadow relative-pose anchor across original refreshes it could skip. If that older anchor expires during an original carry, it charges an extra query instead of counting postponement as a permanent saving. Net is skips minus extras, divided by observed geometric queries.

| Start | Window | Geometry queries | Shadow skips | Gross | Extra shadow queries | Net skipped | Net fraction |
|---|---|---:|---:|---:|---:|---:|---:|
| heap1000 | whole | 455,413 | 26,632 | 5.85% | 18,239 | 8,393 | 1.84% |
| heap1000 | late60 | 43,976 | 8,795 | 20.00% | 6,403 | 2,392 | 5.44% |
| heap2000 | whole | 846,494 | 44,344 | 5.24% | 29,320 | 15,024 | 1.77% |
| heap2000 | late60 | 68,928 | 10,618 | 15.40% | 7,336 | 3,282 | 4.76% |
| dolls160 | whole | 707,718 | 7,956 | 1.12% | 1,625 | 6,331 | 0.89% |
| dolls160 | late60 | 385,281 | 2,098 | 0.54% | 329 | 1,769 | 0.46% |
| rain5000 | whole | 613,308 | 270,173 | 44.05% | 8,906 | 261,267 | 42.60% |
| rain5000 | late60 | 205,455 | 118,416 | 57.64% | 5,074 | 113,342 | 55.17% |
| wall | whole | 0 | 0 | 0.00% | 0 | 0 | no queries |
| wall | late60 | 0 | 0 | 0.00% | 0 | 0 | no queries |
| tower20 | whole | 441 | 393 | 89.12% | 24 | 369 | 83.67% |
| tower20 | late60 | 9 | 9 | 100.00% | 0 | 9 | 100.00% |

This is a budget-schedule census over the **unchanged original trajectory**, not an execution of hypothetical anchored geometry. The shadow sees current positive-pair episodes from the original run; it does not invent contacts after a hypothetical extra query. No actual geometry call is skipped or added. These observations would qualify a proposed implementation for a full quality test only if both gates passed. They did not.

Scope is positive awake convex contacts, excluding sensors, ground triangles, held/sleeping groups, stale contacts, new moving bodies, predicted-motion kicks and character stand-ins. Unchanged fixed bodies are eligible. Original `room=0` invalidations remain a mandatory refresh. In the two heap rows every positive geometric query is in scope; failure is not caused by excluding their positive contacts.

## One relative pose is enough; immutable geometry still costs space

In body A's frame, A is fixed. Let `t,q` be B's COM translation and rotation relative to A, with `t0,q0` from the last modeled query. The diagnostic bound is:

```text
length(t - t0) + reach_B * angle(q * inverse(q0)) + 0.000001 m < 0.003 m
```

The rotational term bounds every point of B by its reach from the COM. A's absolute turn is already accounted for when expressing B in A's current frame. Common rigid rotation cancels, so a second absolute orientation is not needed for this geometric bound. The 1 micrometre guard is diagnostic conservatism; no production numerical certificate is being claimed.

The compiler measures `Pose` at28 bytes (seven f32s), `Pair` at32 and a wrapper containing Pair plus Pose at60: **28 additional bytes per pair**, before any validity/version bookkeeping. That pose cannot also replace immutable contact geometry. A simple generic representation storing a normal in A and two local surface anchors for each of four points is **108 bytes per manifold**, measured by the compiler. Contact IDs, point count and current impulses can remain in the existing manifold. This is a straightforward projected representation, not a proven minimum; planes and sparse points could compress it, but no implementation was selected.

Peak observed populations and simultaneous additional bytes projected as `pairs*28 + manifolds*108`:

| Start | Peak pairs | Peak manifolds | Peak simultaneous added bytes |
|---|---:|---:|---:|
| heap1000 | 6,543 | 2,708 | 474,988 |
| heap2000 | 13,786 | 5,498 | 979,316 |
| dolls160 | 12,999 | 4,529 | 840,112 |
| rain5000 | 11,063 | 9,845 | 1,357,448 |
| wall | 1,296 | 1,296 | 176,256 |
| tower20 | 20 | 20 | 2,720 |

The observer uses a diagnostic map and worker event vectors, which have their own bookkeeping overhead; those are not the proposed production layout. It adds no saved fields. Since the gate fails, no choice between saving anchor state and deterministic invalidation on save is needed, and no existing snapshot/replay contract changes.

## No-behavior-change proof

The finalized diagnostic executable, including its shadow-cache updates, matches the uninstrumented selected policy after every step on heap1000, heap2000 and crowd160: **720 complete saved-state pairs, 1,433,766,956 bytes**, identical. The serialized data includes contact events, gaps, impulses and load history. Final physical digests also match the existing uninstrumented witnesses for both heaps, the crowd, rain and tower. The wall is the additional requested start.

The observer fields live in Space/Worker diagnostic storage outside their explicitly written physical archive; neither Pair nor Manifold is extended. No routine full verification or timing was run. Whole-repository verification belongs to CI.

## Reproduce

From the repository root with Python and the pinned Blood environment on Windows:

```sh
python tools/physics/anchor_prepare.py --source-ref 021ae2361e3325e81de5a5b7411c9701e19e9fdcdbeafdd367f86a769c516b9a --out .scratch/anchor-repro
python tools/physics/anchor_count.py --fixture .scratch/anchor-repro --out .scratch/anchor-repro/counts.json
```

The preparer builds both `count.exe` and the observer-aware `archive.exe`. For a byte proof, use an uninstrumented selected-policy archive carrier as `--base` and this fixture as `--candidate` in `tools/physics/archives.py`, with `--widths 1 --cases heap:1000,heap:2000,dolls:160`. Do not overwrite the observer archive with the generic archive builder: its post-step cache drain is intentional. Preparation reads the named repository revision and hashes every Blood input; the runner records the executable hash and all per-step counters, including compiled layout sizes and populations. Run counting and the two-process archive comparison in sequence.

[Six-scene per-step census, gate and fingerprints](phys3-anchored-budget/counts.json), [complete unchanged-state proof](phys3-anchored-budget/observer-unchanged.json).
