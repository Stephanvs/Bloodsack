# Blood 0.0.30

The engine, the design workspaces and games made by `sack new` now pin Blood
0.0.30. Use the [official release](https://github.com/anomalyco/blood/releases/tag/v0.0.30).
The CI installer verifies the release's Linux x86-64, Windows x86-64 and macOS
arm64 archives against its published SHA-256 digests, including cached archives.
Clang 16 remains sufficient on x86-64. Non-Windows arm64 now requires upstream
Clang 18 or Apple Clang 17.

## Existing games and rebasing branches

A game owns the engine that `sack new` copied into it. Updating this repository
does not update that game's copy. Back up or commit the game, update its compiler
pin, then run `blood pkg update` with 0.0.30. Games keep their provide lists;
custom frame-layer replacements use `Plan.replace` as described below.
The numeric changes below preserve the existing solver results. `sack new` already inherits the engine workspace pin; it has no
separate compiler version to change. Its tests retain their deliberately different
`9.8.7` pin so they continue to prove inheritance.

Frame layers also used to rely on bundle member order, which neither installed
guide promised. The renderer now completes shared surfaces and queued
replacements after every layer has listed. A game's provide list stays the
same. A custom layer that catches another layer's pass name in `run` should
use `Plan.replace` and draw its own name instead. The [small reproductions and
native comparisons](research/bundle-order.md) retain both compiler outputs,
any-order regressions and the controls for small cross-release picture changes.

The cluster view and its companion clip matrix also preserve the shader's f32
dot arithmetic. A changed cut exposed a pre-existing full-blend rounding sliver
after posing; CPU and GPU positions now return the coarser endpoint directly.
The packed bake is unchanged. [Diagnosis and controls](research/cluster-precision.md).

Particle ground and wall projections also keep f32 dot sums, matching their
existing shaders. This preserves exact CPU/GPU parity for bouncing hill sparks
and constrained particle budgets. [Method](research/fx-precision.md).

Walkers' stored `made.glb` is regenerated with the unchanged 0.0.30 generator.
Its JSON, geometry, animation names and 51,972-byte size are unchanged. Small
inverse-bind and walk-rotation roundoff differences remain below the unchanged
independent oracle limits; twelve sampled poses render byte-identically.
[Measurements](research/walkers-0.0.30.json).

The mechanical patterns are:

1. Change `toolchain: "0.0.27"` to `toolchain: "0.0.30"` in workspace manifests
   and live test-fixture strings. This command handles both ordinary quotes and
   the escaped quotes in Blood test strings, and visits only tracked Blood and
   Python files:

   ```sh
   python -c 'from pathlib import Path; import subprocess; q=chr(34); old="toolchain: "+q+"0.0.27"; new="toolchain: "+q+"0.0.30"; escaped="toolchain: "+chr(92)+q; files=subprocess.check_output(["git","ls-files","*.blood","*.py"],text=True).splitlines(); [(p.write_text(s.replace(old,new).replace(escaped+"0.0.27",escaped+"0.0.30"),encoding="utf-8",newline="\n")) for p in map(Path,files) if p.parts[0] not in ("website","art") and (s:=p.read_text(encoding="utf-8")) != s.replace(old,new).replace(escaped+"0.0.27",escaped+"0.0.30")]'
   ```

2. Regenerate locks, rather than editing their revisions or content hashes. From
   the repository root, one command updates every tracked lock in its workspace:

   ```sh
   python -c 'from pathlib import Path; import subprocess; files=subprocess.check_output(["git","ls-files","*package.lock"],text=True).splitlines(); [subprocess.run(["blood","pkg","update"],cwd=Path(f).parent,check=True) for f in files]'
   ```

3. Keep the updated `.github/scripts/install_blood.py` when rebasing. It contains
   the official 0.0.30 digests; `python .github/scripts/test_ci.py` checks that
   corrupted cached archives cannot execute.
4. Update active version instructions and tool-generated fixture pins. Keep the
   compiler version attached to historical measurements: those numbers were
   measured on 0.0.27 and have not become 0.0.30 results.

5. Preserve solver dot precision with one command after rebasing onto this change:

   ```sh
   python docs/design/float_dots.py --write
   ```

   `--package phys3` limits it to the 3D solver; `--blood PATH` and `--db ABSOLUTE_PATH`
   select a private compiler and store. It changes `Vec3` calls in `phys3` and
   `soft`, and `Vec2` calls in `phys2`, to their private `dot32` helpers. Soft's
   existing eight-wide `Vecs.dot` gets the same explicit name and arithmetic.
   The existing `phys3.D3` helpers keep `f64` arithmetic under `dot64`.
   Known quaternion comparisons are written as `math.Quat.dot`; soft's unrelated
   point-insertion operation is written as `Piece.dot(mut p, ...)`.

   This is a checked migration, not inference from variable names. Only those
   receiver types implement the replacement methods. The script runs the smallest
   package check after editing and restores every original byte on failure. A new
   `D3` helper outside the listed functions needs an explicit `dot64` call; a new
   quaternion comparison needs its explicit type. A misclassified receiver is
   refused. With no `--write`, the script is a source guard used by CI. A mutation
   that reintroduced ordinary dot arithmetic in joint placement made it fail.

## Why the solvers need their own dot products

The new math package sums `Vec2`, `Vec3`, `Vec4` and quaternion dot products in
`f64`, then rounds once to `f32`. The old vectors rounded every product and sum
in `f32`. Four existing tests exposed the difference: exact scalar/SIMD cone
placement, a rider on a cut 3D bridge, a rider on a pushed 2D crate, and a soft
storm continued from a snapshot. All four passed on unchanged 0.0.27 source,
failed with ordinary 0.0.30 math dots, and passed with the explicit helpers.
No test limit or comparison was loosened.

Identical reachable dot probes were emitted as LLVM IR with both compilers.
The 0.0.27 scalar dot has three `fmul float` and two `fadd float` operations.
The 0.0.30 library dot has six `fpext`, three `fmul double`, two `fadd double` and
one `fptrunc`. The explicit helper and eight-wide dot retain the same float
operations on both compilers. Neither contains a fused multiply-add, and both
build manifests specify `-ffp-contract=off`.

The related audit covered `phys2` contacts, `soft` packs and restoration, the new
liquid sea, ordinary and paged ground uniforms, FX shader geometry, and replay
seeking. Only the two additional solver failures above required changes. Sea
waves and FX's exact geometry already spell out their float operations; ground
and replay have no changed dot in their paired calculations. This audit did not
compare every native and browser picture.

The official migration files for 0.0.28, 0.0.29 and 0.0.30 and their release notes
were reviewed. `blood rewrite` refuses a live Windows filesystem, so this change
uses the explicit edits above. On Linux and macOS, the release migration preview
is `BLOOD_TOOLCHAIN=local blood rewrite --from 0.0.27 --to 0.0.30`. The environment
override allows a trusted older pin to be read before it is changed; 0.0.30 no
longer automatically dispatches to older checkout pins.

## Verification

The whole-workspace check and sack tool build pass on the verified official
Windows archive. The upgrade uses a private extracted compiler and cache; the
installed compiler and other workers' 0.0.27 toolchains are untouched.

- All 551 tests of the changed `phys3`, `phys2` and `soft` solvers pass, with no
  refusals or skips. The requested sack/render/web/tool group contributes 823
  other passing tests; liquid/ground/replay/FX contribute 183. One Linux-only tool
  test was skipped on Windows.
- Both new starter workspaces pin 0.0.30 and pass their four headless game tests.
  The 3D browser build passes, and its native entry emits 221 Linux x86-64 IR
  shards. IR emission does not prove a Linux link or runtime.
- The 14 CI helper tests pass, including corrupt-cache refusal. The source guard
  passes and rejects a deliberately reintroduced scalar/SIMD mismatch.
- A 0.0.27 physics snapshot at step 200 resumes on 0.0.30 to the same step-400
  digest, `5209265081732275098`, with 7,798 contacts and 3,529 pairs. An identical
  135-frame starter recording reaches an identical final world and engine state
  on both compilers (128 fixed steps). These are witnesses, not a promise that
  every game using the math package ends identically across compiler versions.

Full verification remains pending CI.

## Size and time

[Recorded samples](blood-0.0.30.json). Release builds on the same Windows machine,
using separate private compiler caches. The starter differs only by its compiler,
locked packages and equal-length namespace. None of the three changed solvers
belongs to its copied package closure.

| Measure | 0.0.27 | 0.0.30 |
|---|---:|---:|
| 3D starter wasm | 4,782,031 bytes | 4,521,342 bytes |
| Warm compiler median, three runs | 2.995 s | 2.364 s |
| First complete `sack build --web`, one run | 94.776 s | 87.434 s |
| Heap step median, six runs | 2.3342 ms | 2.3649 ms |
| Heap step range | 2.2071 to 2.6221 ms | 2.2322 to 2.7256 ms |

The wasm is 5.45% smaller and the warm compiler median is 21.06% lower. Warm
compiles use `build sack_probe.main --release --opt s --target
wasm32-unknown-unknown --emit cdylib`, changing only the output filename between
runs. First-build wall time includes the tool's preparation and is one observation.

The heap is the existing `phys3_check.load.main` workload: 1,000 boxes on hills,
sleeping disabled, 400 steps at 1/60 s. Timing surrounds only the 400-step loop,
excluding setup, process startup and digest output. After one warmup per compiler,
three rounds ran in `27, 30, 30, 27` order, six samples each. Every run has the same
digest, contact count and pair count. The median rises 1.32%; the ranges overlap.
The shared machine was not exclusively reserved, so these samples do not establish
a runtime regression or an improvement.

## Useful follow-up opportunities

- **0.0.28:** `motion.WheelEase` and `WheelDeltaKind` could smooth notched menu
  scrolling while retaining precise-wheel input.
- **0.0.29:** `@sealed` could express engine-owned contracts directly, replacing
  private marker conventions after a separate API review.
- **0.0.30:** the corrected baked-constant layout digests make staged-build
  experiments safer when retained data layouts change.

These are follow-up candidates; this upgrade adopts none of them.
