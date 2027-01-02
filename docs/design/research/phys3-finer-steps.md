# Fewer automatic finer steps, with the quality cost shown

Measured on 2027-01-02, Blood 0.0.30, Windows x64, Ryzen 9 5950X. The control is `d872b0362216c61cd0072522b41751ede2756dbd1dad59674b2118b9f53631ce`. No compiler pin changes. All quality and exact-count jobs use one thread; at most two independent jobs run together. Their elapsed time is not a speed measurement.

## Decision

Use 4.5/15 mm load thresholds, with 60% hysteresis (2.7/9 mm), and keep `MOST_APART` at 1,024. It removes 30.89% of normal-point solve passes in heap1000 and 10.05% in heap2000. It accepts a worst matched-start increase of 3.889462 mm in final tower contact overlap. All 120 sampled towers stand, all 36 bowls reach sleep, the light-crate witnesses stand, and none of the ridge/peak witnesses cross the ground. The crowd's peak joint gap remains 212.52654 mm.

The original automatic acceptance gate was 25% fewer passes in heap2000 with no lost tower or restless bowl. No combination reached it: the two combinations save only 4.41%. The coordinator explicitly chose thresholds alone after reviewing the complete table, accepting the smaller gain at 2,000 and prioritizing the 1,000-body case. This is a quality/work tradeoff, not a bit-exact optimization. Saved-state shapes still load; simulations and recordings with loaded contacts can develop differently.

## The complete result

Falls are out of 120 tower starts; restless bowls out of 36 means no `rest_step` within 2,400 steps. The receipt's `awake` field is sampled at ten seconds, **not** at the eventual rest time. Sway is the greatest top displacement in the final ten seconds of five unslept 20-crate towers after five seconds settling and a further minute. Overlaps are millimetres. Four rightmost columns are exact normal-point solve passes per step, excluding warm start, bounce and joints. A dash means exact work counting was not requested for that rejected policy.

| Policy | Falls | Restless | Late sway | Tower overlap | Heap overlap | Heap1000 passes | Heap2000 passes | Rain5000 passes | Tower20 passes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 0 | 0 | 0.379 | 4.608 | 327.775 | 65042.6 | 147955.1 | 217175.6 | 1274.1 |
| threshold15 | 0 | 0 | 0.461 | 8.089 | 285.545 | 44951.2 | 133091.7 | 217250.7 | 1267.7 |
| threshold20 | 4 | 0 | 19.246 | 8.132 | 277.369 | — | — | — | — |
| relative | 1 | 0 | 17.375 | 9.633 | 364.593 | — | — | — | — |
| cap2048 | 0 | 0 | 0.379 | 4.608 | 262.022 | 65042.6 | 146276.9 | 217175.6 | 1274.1 |
| cap4096 | 0 | 0 | 0.379 | 4.608 | 262.022 | 65042.6 | 146276.9 | 217175.6 | 1274.1 |
| calm-flat | 2 | 0 | 0.379 | 4.608 | 341.114 | — | — | — | — |
| grow-slow | 23 | 0 | 0.423 | 9.485 | 273.851 | — | — | — | — |
| threshold15-cap2048 | 0 | 0 | 0.461 | 8.089 | 348.859 | 44951.2 | 141431.2 | 217250.7 | 1267.7 |
| threshold15-cap4096 | 0 | 0 | 0.461 | 8.089 | 348.859 | 44951.2 | 141431.2 | 217250.7 | 1267.7 |

Heap overlap is the largest cached `Space.measure().overlap` during the first 240 steps, including the initial fall. It is not a fresh post-step geometric penetration query. Tower overlap is the deepest final contact, not cumulative top sag; comparing the maxima of two policies is different from the worst matched-start delta. Bowl peak overlap is 38.646862 mm under both old and selected rules; worst bowl joint gap is 10.588139 → 10.734782 mm. Every bowl sleeps by 17.75 s before and 17.6833 s after. Full-minute tower displacement is 29.79994 → 37.958656 mm, mostly settling drift; late-ten-second sway is 0.37886867 → 0.46134207 mm, and late peak top speed is 0.63449776 → 0.7592438 mm/s. All five unslept towers remain standing.

Tower kinds are `(crate count, top load in crate weights)` = `(20,0), (30,0), (20,10), (3,100), (10,100)`, with seeds 1–24, unit-metre crates of 300 kg and 1,200 steps per start. The old/new tower table is maintained in [SOLVER.md](../../../engine/phys3/SOLVER.md#towers-and-heavy-loads).

Other quality rows per policy: bowl seeds 1–36, light crates of 3 or 30 kg under 300 kg (seeds 1–8 each), the five-tower minute, the 200-body ridge/peak fall for 1,800 steps, retained mixed heap2000 for 240 steps, and the 160-ragdoll crowd for 240 steps. That is 176 observations × ten policies = 1,760, plus ten late-motion observations. Every original minute digest and full-sway value matches its late-motion rerun.

## Rejected rules

All variants start from the control, not from one another. `threshold15` uses 4.5/15 mm, `threshold20` 6/20 mm. `relative` divides load depth by the smaller body's thickness and uses 1%/3%, with 60% hysteresis. `cap2048` and `cap4096` only raise the independent-body cap; the two combined variants also use 4.5/15 mm. `calm-flat` removes load-scaled speed tolerance and always gates at 0.05 m/s. `grow-slow` changes `(1.2,0.0001)` growth to `(1.1,0.00005)`.

6/20 mm loses the heavy ten-crate tower at seeds 2,12,13,19. Relative thickness loses a tower and exceeds the allowed extra sinking. Flat calm gating loses two; slower growth loses 23. Raised caps alone save only 1.13% at heap2000 and nothing in the other three starts. Combining a raised cap with the selected thresholds is worse than thresholds alone: trajectories and contact packing change, so the gains do not add.

The focused regression uses the smallest tower kind that fell at 6/20 mm, ten crates with a hundredfold top load, seed 2, twenty seconds. At 4.5/15 it has 35.726547 mm top sag, 4.900626 mm contact overlap and 25.257675 mm horizontal displacement. At 6/20 its top reaches the floor. The production test passed and the deliberately rejected fixture failed at its height assertion, with one executed test and no refusal. The logs are retained below.

## Why a few requests cover nearly the whole heap

In 240 steps, heap2000 exceeds the 1,024 cap 182 times; the whole space runs at 2× on 73 steps and 4× on 109. The first request is step 58. Mean effective substeps are 10.6667, despite only 205.18 bodies directly requesting help per step on average: the marked connected closure has median 1,969 and maximum 1,978. Body-step shares at 2×/4× are 30.4167%/45.4167%.

Heap1000 never exceeds the cap but its marked closure has median 993 and maximum 995, versus 76.32 direct requests per step. Mean effective substeps are 9.37297. With selected thresholds the heap2000 mean is 9.550; raised caps alone 10.415, combinations 10.017. Rain remains effectively four substeps.

Aggregated instantaneous and smoothed load-depth samples, bin upper edges in mm. Zero is its own bin; the last is unbounded. These count observations across substeps, not unique contacts. Smoothed depth exceeds 3 mm in 1.17%/1.57% of heap1000/2000 samples, and 10 mm in 0.0182%/0.0452%.

| Upper mm | Heap1000 raw | Heap1000 smoothed | Heap2000 raw | Heap2000 smoothed |
|---|---:|---:|---:|---:|
| 0 | 148256 | 126851 | 293675 | 250446 |
| 0.25 | 155559 | 173717 | 281727 | 314991 |
| 0.5 | 78258 | 82558 | 155497 | 164673 |
| 1 | 58253 | 59938 | 124994 | 129514 |
| 1.8 | 25910 | 25779 | 67556 | 67803 |
| 3 | 9123 | 9018 | 25116 | 25428 |
| 4.5 | 3661 | 3279 | 9015 | 9148 |
| 6 | 1797 | 1305 | 4042 | 3262 |
| 10 | 1867 | 986 | 4196 | 2375 |
| 15 | 588 | 88 | 1459 | 438 |
| 20 | 161 | 0 | 474 | 0 |
| 30 | 74 | 0 | 243 | 0 |
| 50 | 11 | 0 | 74 | 0 |
| 100 | 1 | 0 | 10 | 0 |
| 300 | 0 | 0 | 0 | 0 |
| >300 | 0 | 0 | 0 | 0 |

The census digest matches its uninstrumented control. Exact-count carriers also match corresponding uninstrumented quality/cost digests. Both raised caps match every complete saved-state byte after every step on heap1000 and crowd160, where they should have no effect: combined 960 state pairs and 1,656,255,128 bytes. Selected-policy serial versus 1,2,3,all-32-thread runs match 2,880 complete states and 5,735,067,824 bytes on heap1000, heap2000 and crowd160. This is not equality to the old policy.

## Reproduce without a private reference engine

Run from the repository root with Python 3 and the pinned Blood 0.0.30 toolchain on Windows x64. Keep cache and temporary build files outside the source tree as usual. These tools need no Bones checkout. Use a fresh output directory to avoid mixing revisions; the preparation receipt records the resolved source commit and hashes of every Blood input. It normalizes the selected constants back to the documented old rule before applying each independent variant.

```sh
python tools/physics/finer_build.py --root .scratch/finer-repro --source-ref HEAD
python tools/physics/finer_quality.py --root .scratch/finer-repro --out .scratch/finer-repro/quality.json
python tools/physics/finer_sway.py --root .scratch/finer-repro --quality .scratch/finer-repro/quality.json --out .scratch/finer-repro/sway.json
python tools/physics/finer_work.py --root .scratch/finer-repro --source-ref HEAD --out .scratch/finer-repro/work.json
```

The full quality runner resumes completed rows only while executable hashes match, and limits itself to two single-threaded jobs. After building, baseline plus selected policy can be rerun with `--variants baseline threshold15`; ten policies are the default. Eight fresh standalone witness runs (tower seed2/case4, bowl seed1, heap and crowd for both policies) reproduce every retained field exactly. A fresh standalone baseline exact-count carrier also reproduces every heap1000 per-step count and final digest.

To regenerate the census, prepare `--variant baseline --census`, build `duel.finer.main` as `census.exe` inside that fixture, then run `finer_census.py --fixture FOLDER --out FILE`. To compare complete saved states, build with `build_archives.py FOLDER`, then `archives.py --base FOLDER --candidate FOLDER --cases heap:1000,heap:2000,dolls:160 --out FILE`; widths default to 1,2,3,all. No archive files are kept; bytes are compared as streams after every step.

Cycle trials are secondary. The partial busy-machine set is retained as adverse/noisy evidence and was stopped rather than interpreted as a speed result. No reliable cycle gain is claimed here; quiet confirmation remains pending. Whole-repository verification belongs to CI and remains pending.

## Raw receipts

- [1,760 quality observations and executable/input fingerprints](phys3-finer-steps/quality.json)
- [Ten late-motion witnesses](phys3-finer-steps/sway.json)
- [Census, histogram, requests and closure](phys3-finer-steps/census.json)
- [24 per-step work-count rows](phys3-finer-steps/work.json)
- [Incomplete noisy cycle set, not decision evidence](phys3-finer-steps/cost.json)
- [Cap 2,048 unchanged-state proof](phys3-finer-steps/cap2048-unchanged.json), [cap 4,096](phys3-finer-steps/cap4096-unchanged.json)
- [Focused regression pass](phys3-finer-steps/regression-pass.log), [rejected 6/20 assertion failure](phys3-finer-steps/regression-fault.log)
- [Selected-policy thread-state proof](phys3-finer-steps/threads.json), [standalone reproduction witnesses](phys3-finer-steps/standalone.json)
