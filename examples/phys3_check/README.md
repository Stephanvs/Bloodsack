# phys3_check

Scenes, measures and proofs for `engine/phys3`. Run every command from the root of the repository.

## Proofs

`blood test examples/phys3_check --release --tag proof` runs all tests in `proof_tests.blood`. `-k F4` picks one. `blood test engine/phys3 --release` runs the tests of the package itself.

| Check | Proof | Where |
|---|---|---|
| U1 | Three whole programs: a pile, a walk over a step into a crate, a car | `guide_tests.blood`, `--tag guide`, and the package doc |
| U2 | A game made of `sack` and `phys3`, with one call for the physics. `blood run phys3_check.main -- yard` prints its systems in their order | `yard.blood`, `--tag game` |
| U3 | Stale and foreign ids, a mass of 0, places that are not finite, flat hulls, steps that cannot be. Each leaves the state as it was | `engine/phys3/climb_tests.blood`, `--tag misuse` |
| U4 | Every message names the body or value, the cause and the way out | The same test, and "guide: the five mistakes say what to do" in `guide_tests.blood` |
| U5 | The guide's programs run as tests. Units, ownership, mistakes and limits have a heading each | `engine/phys3/package.blood`, `docs/api.md` |
| Vocabulary | The same small program for `phys2` and `phys3`, compared line by line. Every public name and argument is shared or has a reason | `--tag vocabulary` |
| F1 | Normals and gaps of all kinds of shape against formulas, within 0.1 mm | `-k F1` |
| F2 | Five crooked towers of twenty boxes for a minute with 8 substeps, and a free rotor | `-k F2` |
| F3 | 13,334 sweeps against still and moving panes of 2 cm for each seed, and bodies at 60 to 200 m/s | `-k F3` |
| F4 | Rays, casts and overlaps against a look at each shape alone, with layers, a body to skip, sensors and removed shapes | `-k F4` |
| F5 | A machine of all joints for a minute, and people who fall down stairs with their limits within a degree | `-k F5` |
| F6 | Seams, stairs, walls and corners. Slopes and lifts are in `engine/phys3/mover_tests.blood` | `-k F6`, `--tag mover` |
| F7 | The same answers on many threads, while bodies come and go. Sleep and wake are in `engine/phys3/physics_tests.blood` | `-k F7` |
| Races | `sh examples/phys3_check/races.sh` runs every test with the tag `threads` under the thread sanitizer, after two controls that prove it would see a race. Needs Linux and Clang's sanitizer library | `races.sh`, `threads_tests.blood` |
| Towers | Thirty crates, and ten under the weight of a hundred, stand with no setting, on one thread and on many | `--tag tower` |
| F8 | `python examples/phys3_check/measure.py rain --threads` | `speed.blood` |
| F9 | 100,000 steps twice, 10,000 bodies that come and go, and steps without new memory | `-k F9` |
| F10 | `blood run --release phys3_check.witness.main` plays ten minutes in a window and gives a verdict. `phys3_check.witness.headless.main` does the same without a window | `witness.blood`, `--tag witness` |
| Laws | What holds after every step, in chance scenes that try to break it | `engine/phys3/laws_tests.blood` |

## Measures

- `blood run --release phys3_check.main` prints the quality table, with the median and the worst of 32 runs where chance has a part. It names the seeds and pile sizes.
- `blood run --release phys3_check.main -- seeds 1 32` prints each bowl and ragdoll fall as CSV: overlap, joint gap, awake bodies and energy at 10 s, peak energy gain, and first rest through 40 s. `seeds 33 32` gives a disjoint sample for measuring the spread between starts. Compare a change on the same seeds, and compare the old version on the disjoint seeds too. A worst case alone can move by tens of percent in a chaotic pile.
- Save those three CSVs, then run `python examples/phys3_check/compare_seeds.py old.csv new.csv other.csv`. It prints their medians, means, worst cases, and the distances between their cumulative distributions. This is a description of the spread, not a significance test or an automatic pass.
- `blood run --release phys3_check.speed.main -- rain` times 5,000 awake boxes, on one thread and on all. `tipped` in the place of `rain` is 4,000 boxes tipped out among 400 crates that sleep, and `rolling` is 20 balls that roll over 5,000 crates that sleep.
- `ragdolls60` and `ragdolls160` time 60 and 160 people of eleven parts, falling in a seeded column, for 240 steps; `ragdolls5` and `ragdolls20` are small-crowd controls. `mixed2000` and `mixed5000` use the seeded mixed-shape bowl with that many loose bodies and no people, for 240 steps. `pyramid` uses 40 staggered rows of boxes, 820 loose bodies, for 600 steps. Each has one fixed floor and disables sleeping. These are repository fixtures with new local baselines; the old Linux comparison sources were not retained, so its milliseconds are not directly comparable.
- `python examples/phys3_check/measure.py [fall|stand|rain|rest|tipped|rolling] [--threads]` times fixed workloads and counts CPU cycles. Windows only.
- `blood run --release phys3_check.lab.main -- chain` compares ways to solve joints. `-- 10` compares solvers on a stack.
- `blood bench examples/phys3_check` times a pile of a thousand boxes.

## On a screen

`blood run --release phys3_check.witness.main` is a walk of ten minutes that needs nobody: over hills, up the stairs, across a gap on a moving platform, down a ramp, up with a lift, and through crates and people who fall. It saves a picture for every minute in `.blood/witness`. At the end it says how deep the walker ever was in the ground, a step or a platform, and for how long it got stuck. The exit code is 1 when that is too much. The arrows take over, Space jumps, and V shows the points that press. `blood run --release phys3_check.witness.headless.main` walks the same way without a window, in about half a minute.

![Among the crates and the people](pictures/witness.png)

`blood run --release phys3_check.view.main` shows hills, a tower, a car, falling people and a walk among them. Arrows walk, Space jumps, C crouches, S slows time. Hands off, it plays by itself.

`blood run --release phys3_check.view.main -- --offscreen --frames 36000 --dump state.json` is a walk of ten minutes. The two pictures are frames 640 and 700 of it, in slow motion: every point that presses is a dot, with its force as a line.

![Feet meet the ground](pictures/landing_1.png)
![Two people have landed](pictures/landing_2.png)
