# A bit-exact shortcut in final contact reporting

2027-01-02, Blood 0.0.30, Windows x64, Ryzen 9 5950X. The control is the selected 4.5/15 mm rule in `1351b2aba27c8a59d8991ec2ddf32b484faa838e4e00c86144e446ae186a4592`, cap 1,024. This is separate from the intentional threshold-policy change.

## What can be skipped

`report` belongs to the Move stage. It scans manifold gaps and impact speeds to decide whether a pair is touching and, when it has just begun, where it hit fastest. Its final predicate is `pushed || least <= TOUCH_GAP`.

For a pair that was already touching, any current manifold with `pushed = true` proves that final predicate true. `Began` needs the old touching flag false; `Ended` needs the new predicate false. Neither can occur on this path. The gaps, minimum and fastest-point choice therefore have no reader. The loop can stop as soon as it sees that Boolean certificate and leave the existing final assignment unchanged.

Every other path retains the old operations and their order. A new pushed pair still scans every manifold and chooses its full event payload. An old pair without a push still checks gaps and can end. Sensors, held pages and empty untouched pairs retain their existing handling. No approximation, floating-point reassociation, new persistent state or changed archive layout is involved. Skipped floating-point minima are unused, including if they would see unusual NaN or signed-zero inputs.

## Exact work removed

Counter-only copies count eligible pairs, possible manifolds and points, actually scanned gap manifolds and points, and certificate hits. They do an extra accounting traversal and are never timed. Both carriers have identical per-step eligible populations and final physical digests; those digests also match the selected-policy uninstrumented witnesses. The field called scanned manifolds counts gap/fast scans, not the metadata read used to inspect `pushed`.

| Start | Steps | Old gap-point scans | New gap-point scans | Skipped | Pair short circuits |
|---|---:|---:|---:|---:|---:|
| heap1000 | 240 | 702,922 | 163,294 | 76.77% | 347,305 |
| heap2000 | 240 | 1,410,924 | 323,520 | 77.07% | 701,827 |
| dolls160 | 240 | 387,618 | 251,961 | 35.00% | 120,825 |
| rain5000 | 180 | 4,888,140 | 143,060 | 97.07% | 719,660 |
| tower20 | 1200 | 96,000 | 136 | 99.86% | 23,966 |

These percentages describe **reporting work only**, not the whole Move stage or whole-step speed. Geometry placement, fat bounds, CCD and momentum work are unchanged. Motion being small is not grounds to skip those. Free-body CCD already has a rushed gate, and joined-body CCD has a thickness/movement gate.

## State and event proof

Uninstrumented control serial versus candidate at 1,2,3 and all 32 threads, 240 steps for heap1000, heap2000 and crowd160: **2,880 complete saved-state pairs, 5,735,067,824 bytes, identical after every step**. `Space.to_bytes` includes both ordinary and deferred contact events, all saved contacts and warm-start data. This is not a final-pose/digest-only check.

The focused event check runs the existing contact/sensor begin/end regression and a new unslept resting ball. After 180 pushed steps it saves/restores, receives an upward kick, separates, then lands again. It requires exactly two beginnings and one ending, an ordinary landing normal and position, an impact speed between 4 and 6 m/s on return, and stable final height. A speculative landing can have a positive gap when its event is emitted, so the position tolerance is the existing event test's 0.1 m rather than an invented 0.02 m. No whole-repository check was run; CI remains pending.

## Reproduce

No private third-party fixture is required. With Python and the pinned Blood environment, from the repository root:

```sh
python tools/physics/last_prepare.py --source-ref 1351b2aba27c8a59d8991ec2ddf32b484faa838e4e00c86144e446ae186a4592 --root .scratch/last-repro
python tools/physics/build_archives.py .scratch/last-repro/baseline .scratch/last-repro/candidate
python tools/physics/archives.py --base .scratch/last-repro/baseline --candidate .scratch/last-repro/candidate --cases heap:1000,heap:2000,dolls:160 --out .scratch/last-repro/states.json
python tools/physics/last_count.py --root .scratch/last-repro --out .scratch/last-repro/counts.json
blood test engine/phys3/physics_tests.blood --release -k report
```

The preparer makes four independent source copies: uninstrumented control/candidate for states and cycles, and counter-only copies. It removes the recognized shortcut before constructing the control, so later source revisions containing it can also be audited. All input and executable hashes are retained. Run at most two heavy jobs at a time; the archive runner itself uses two processes, so run counting afterwards. Quiet paired cycle confirmation is pending the coordinator's signal. No cycle or total-speed gain is claimed from counts alone.

[Complete state proof](phys3-last-stage/states.json), [per-step counts and fingerprints](phys3-last-stage/counts.json), [focused event checks](phys3-last-stage/events.log).
