# Tile-stream collision delivery

Implementation: `ee71f32a2fdc386591f5096d4491746b0c64d8743b5cfb83445e89bc63839f6a`. Indexed-actor and notice follow-up: `99b6cbcf0b2b6bbb81913d8e325d59f11db7c65804bc1d799d3ec0d7e3090160`. Base: `207ec96d58fc7e02a989fe6389e226152b29d5f84562ccdc0f7ecb7aa6efe4de`.

A game uses the existing call for ordinary maps and streams:

```blood
w.phys.stand_on_tiles(mut w.maps, w.transform)
phys2.step(mut w.phys, mut w.transform, mut cx)
```

`TileStream` supplies `sack.TileGround`. After the directory gives its bounds, missing fine pages hold affected moving contact/joint groups while unrelated groups continue. The first cold step holds safely. A held group keeps its collision, pose, velocity, sleep and joints; waiting steps discard force/impulse commands. The scene's problems show a held count after half a second of a continuous wait, and immediately for a wait requiring a repair. Recovery or source removal returns a previously shown count to zero.

Ordinary `TileMap` and streamed stores have distinct cache identities. They can share a physics part, in either call order; emptying one store preserves the other. The ordinary solver's step body stays unchanged. Optional waiting data follows existing solver fields, retaining their offsets. Actor tables use stable body names and entity indices, with complete-id validation for generation reuse. Collection, hold marking, mover access, rider lookup and lift deduplication do not scan the actor list for each body. Alternating actor and entity-table buffers are reused.

The edge builder is shared. Streams sample the owning page's immutable halo, even when the neighbouring page is absent, and build integer geometry in chunk-local coordinates. Whole/rim-sensitive marks prevent unrelated chunk rebuilds. Matching finite translated/rotated placements work; a mismatch between `TileStyle.place` and the map entity's transform is named.

## Admission and memory

The complete camera/pin union has at most 64 pages, with at most 1,024 collision chunks across 16 layers. Admission reserves body/group workspace, chunk-cache rows, retained geometry, builder scratch and checkpoint copies before geometry construction. Full cells count only potentially open sides; buried cells must not falsely exhaust the default 64 MiB allowance. Shapes retain a conservative vertex envelope, including edge splits. Admission counts retained unselected cache pages too and evicts only ready pages outside the new complete selection, without outstanding request ownership. Collision reservations retain their high-water capacity while the source lives, including reusable solver buffers. These are source reservations, not process RSS.

Pins include enabled sleepers, movers, prospective ECS bodies and bodies added directly to `Space`. A late addition or unsupported change after selection is held and named. Wrong layers, nonfinite/missing transforms, mismatched placement, parallax, scale, missing follow, missing refresh, failed pages and refused reservations are named. Custom `TileGround` implementations sharing a physics part provide distinct stable `tile_source` names.

## Proof cases

- A 30 m/s mover runs 900 fixed ticks with the next page delayed until frame 150. Its height stays at least 1.48 m over the 1 m floor, it waits rather than falling, and it finishes beyond x=470 m.
- A joint spans ready and late ground. Both bodies keep exact poses and velocities while an unrelated body falls. Repeated forces and impulses do not accumulate; the joint survives and resumes.
- A contact group holds a body outside the source footprint when its neighbour waits. A shared fixed floor never joins unrelated moving groups.
- An enabled sleeper normally pins its page. A forced cache eviction exercises the fallback: 40 waiting steps, a source checkpoint, page return and another 40 steps preserve the exact pose and sleep, without a nudge or geometry replacement.
- New ECS bodies hold in the cold step. Full snapshots, continuation and recorded input end with identical dumps and physics bytes.
- Negative chunks, slopes, flips and one-way edges match ordinary-map ghost geometry with an adjacent page absent. Translated and rotated placements share drawing/collision coordinates.
- A dense solid world crosses chunk and page seams at 30 m/s within the default allowance. Resident-cache pressure is trimmed before admitting a larger collision reservation.
- Bounds include the outer face of the last cell, and inverted bounds remain empty. A map moved while waiting restores unchanged geometry at its actual new pose. Held direct-body teleports apply once their destination is ready. Engine rider lifts wait for destination selection without blaming author order. A custom source missing paging metadata holds safely and names the missing implementation.
- Mixed ordinary/stream stores survive either call order and independent removal. An unchanged named ordinary map allocates nothing over 100 refresh calls and keeps identical physics bytes.
- Hostile snapshot counts refuse before allocating their requested vectors. A 65-page pin union and out-of-range chunk coordinates refuse without replacing existing pins. Geometry reservations cover actual builder/solver allocation and two checkpoint copies in the tested scene.

Twenty-two deliberate faults are exercised: omit solver holds; omit mover holds; omit joint propagation; omit contact propagation; use partial resident cells instead of the owner halo; bypass geometry admission; apply held impulses; permit an oversized saved pin count; discard old collision during waiting; omit pins from camera selection; give both map types one cache identity; count buried full cells as exposed geometry; retain excess unselected cache pages at admission; compare a waiting chunk against the latest requested map pose rather than its actual body pose; forget a direct-body target; lift a rider before selecting its destination; omit the missing-metadata fallback; accept a reused body id through its index; accept an unrelated entity through its index; show every transient wait; suppress immediate fault notices; and discard the carried wait age. Each is required to fail a runtime assertion, with no compiler refusal.

## Streamed-body scaling

The streamed workload uses one ready tile page and separated, awake circles with zero gravity. Every tick runs the actual `TileStream.follow`, collision selection and `phys2.step` path. Actor indices, group work and physics are included. Each child is pinned to one allowed logical processor before the 120-step warmup. A sample is the difference of process cycle counts between 50-step and 250-step runs, divided by 200. Five independent samples are taken for each size, in order 200, 1,000, then 4,000. This measures a fixed resident region with direct `Space` bodies; it does not measure page churn, dense contacts or joint networks.

| Awake bodies | Median cycles/step | Range | Median cycles/body |
|---|---:|---:|---:|
| 200 | 208,215 | 155,569 to 230,299 | 1041.1 |
| 1,000 | 910,009 | 692,795 to 1,229,243 | 910.0 |
| 4,000 | 3,858,570 | 3,283,951 to 4,798,014 | 964.6 |

The final readings at `99b6cbcf0b2b6bbb81913d8e325d59f11db7c65804bc1d799d3ec0d7e3090160` grow 18.53 times for 20 times the bodies. They support approximately linear cost in this scene. The process-cycle ranges show the uncertainty; no wall-clock result is used.

Final revision and samples are in the readings file. The repeat command is:

```sh
python examples/phys2_check/cycles.py STREAMED --load tiles200,tiles1000,tiles4000 --runs 5 --samples --one-core
```

Build `STREAMED` with `blood build phys2_check.tile_load.main`. The streamed path retains small per-step selection allocations; the zero-allocation result below applies to unused streaming.

## Ordinary-physics readings

[Interactive readings](tile-collision-delivery.html) and [all samples](tile-collision-delivery/readings.json).

The reference restores only `engine/phys2` to `207ec96d58fc7e02a989fe6389e226152b29d5f84562ccdc0f7ecb7aa6efe4de`; other workspace packages, compiler and settings stay fixed. Both programs are `phys2_check.main`, built in release mode with Blood 0.0.30 from uncommitted sources. Their binary hashes and the recorded source hashes accompany the samples. Subsequent corrections affect tile admission, recovery and reporting; the ordinary `Space.step` body and measured solver kernel remain unchanged. The delivered revision and delivered source hashes are recorded separately. The Windows process cycle counter measures differences between short and long runs, excluding waiting time. There are ten pairs per workload: five before/after, then five after/before. A busy sample spans steps 200 through 800 of 10,000 awake boxes; a sleeping sample spans steps 2,000 through 4,200,000 of 1,000 sleepers. The longer intervals avoid the negative differential samples possible with the original short sleeping interval.

| Workload | Before median cycles/step | After median cycles/step | Paired mean change | 95% interval |
|---|---:|---:|---:|---:|
| Awake boxes | 16,523,930.5 | 16,842,403 | +2.22% | -0.68% to +5.12% |
| Sleeping boxes | 256 | 254.5 | -0.006% | -3.14% to +3.13% |

Both intervals include zero. The readings detect no CPU increase at this precision; they cannot exclude a low single-digit cost in the busy case. Every warm allocation count is zero. State digests match exactly: busy `7018971909952793744`, sleeping `5983456941463616421`. The interval is a Student-t interval for paired percentage changes, with nine degrees of freedom.

Repeat with separately built reference/current executables:

```sh
python examples/phys2_check/cycles.py BEFORE AFTER --load boxes,asleep --runs 5 --long --samples
python examples/phys2_check/cycles.py AFTER BEFORE --load boxes,asleep --runs 5 --long --samples
```

## Verification and limits

The guide and generated API describe the calls and constraints. Native packages pass: physics 271/271, worlds 180/180, benchmark examples 15/15. Core coverage is 502 native passes plus 13 VM-only passes. All 22 deliberate faults are caught by runtime assertions, with zero compiler refusals. The delayed notice survives a checkpoint, resets after recovery and stays quiet for brief arrivals. Refused room, failed pages and missing follow report on their first actionable step. The delivered revision and sample provenance are recorded with the samples. Full verification remains pending CI; no full verification script or card run was used. Rendering code and shader/program inventories were untouched. Persistent editing/saving remains the next delivery.
