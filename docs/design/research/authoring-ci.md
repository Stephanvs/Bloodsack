# Whole-way authoring checks on GitHub

2027-01-02. Audit of the checks that ran only on the computer where pieces are joined, including the Node-only tests, against the Linux workflow and verification dispatcher.

## What was missing

The ordinary package tests cannot see the generated inspector-only copy. `tools/core/design_live.py` discovers every `engine/*/*_live_tests.blood.in` except scenery's dedicated-bank fixtures, generates the real inspector, takes an offscreen picture and tests that copy. Those whole-way authoring tests ran in local rounds, not in GitHub. The build/save/reopen/ordinary-replay proof was also local-only.

GitHub now has independent `authoring-live` and `authoring-build` Linux matrix parts, each with a ten-minute job limit. Both restore the same native libraries and install software Vulkan, use dummy audio and two workers, and enter through the existing `sh docs/design/verify.sh --part NAME` command. All 27 earlier Linux parts remain; none is filtered or shortened. Full `verify.sh` also includes both added proofs.

The live runner still discovers files dynamically; it does not pin today's file list or test count. A missing generated template fails by name, and finding no templates now fails explicitly instead of running an unrelated default selection.

## Manual checks and their CI counterparts

| Local round/pick check | GitHub counterpart or action |
|---|---|
| `blood check`, package tests, examples reached by engine changes, optional full round | Existing root shards, Windows lanes and coverage inventory; unchanged |
| Linux-only call/build availability | Existing Linux native builds and backend comparison are stronger than the local Linux-IR-only build; unchanged |
| `prove.py inspector in_3d` | Existing named proof parts; inspector now requires its release build and offscreen run to succeed |
| `sack check --quick` in two halves | Existing `tools-check` uses the same package inventory; unchanged |
| `design_live.py` | **Added `authoring-live`** with software Vulkan and its own ten-minute limit |
| `design_build.py` | **Added `authoring-build`** with real generated edit, Save, reopen and ordinary-game replay |
| Removed frame-layer service migration proof | Existing full verifier had it, but no matrix part selected it; **also run in `proof-inspector`** |
| Merge-marker scan after cherry-picks | **Added cheap source guard to docs** |
| Ordinary example game needs a `try_game`/`headless` witness | **Added cheap source guard to docs**; two named real-browser host probes remain explicitly reported as probes, not ordinary playable examples |
| Shader stamps, public API generation, quoted source, pin agreement, layer state/edges/pass ownership/float rules | Existing docs part already checks these; unchanged |
| Component shelf and matching physics vocabulary | Existing example/root coverage includes them; unchanged |
| Card-opening-test inventory warning | Existing coverage inventory names excluded tests and platform lanes; hardware-specific gaps remain named instead of being called covered |
| `tools/web/*.test.mjs` behind the optional Edge round | **All 16 Node-only files (94 tests) added to docs**, with two workers and no browser/card/window |
| Real Edge playback, IndexedDB recovery and model/picture comparison | Remain real-host browser proofs; not replaced by the cheap Node checks |
| Joining conflicts, queue/lock management, waiting for another round and pushing main | Coordinator operations, not repository correctness jobs; not copied into CI |

The new Node run exposed one stale `delivery-files` fake Host: runtime `Host.load` now calls `prepareAudio`. The fixture now supplies and counts that method while retaining every delivery-file assertion. Runtime browser behavior is unchanged by that repair.

## Inspector build profiles

People still get a release inspector by default. `sack run --inspect --dev` explicitly builds the generated picture for development; help names that choice, the build line reports it, and both tool switches are consumed before game arguments. Plain `sack run --dev` is refused by name, explaining that plain runs already use development. A focused argument test covers those cases, project paths and retained game arguments.

The two new authoring jobs use `--bootstrap-dev` only for their initial offscreen picture. They still generate the real inspector, discover and run the live tests, save/reopen the edited level, and build/run the ordinary replay. The build fixture prepares its dependencies before registering Hopper and produces its final generated picture once, instead of rendering a redundant preliminary game.

`proof-inspector` retains release and its existing thirty-minute limit. The audit found that it previously ignored the release build/run exit code before checking the generated copy in development; it now requires that release run to succeed. Its Linux job installs software Vulkan too. The template backends choose Vulkan on Linux, Direct3D12 on Windows and Any on macOS.

`prove.py first_hour` and `hand_builder` are additional multi-build scenarios not selected by the current matrix. Neither is called by the audited round/pick scripts. This change does not claim that every optional proof or real-host scenario now runs on GitHub.

## Validation

The 15 small CI/source-guard tests pass, including deliberately planted merge markers and a missing game replay witness. The focused inspector argument test passes (1/1). All 94 Node tests pass on Linux with Node24.24.0, using `node --test --test-concurrency=2 tools/web/*.test.mjs`. The official archive SHA-256 was checked against its published checksum; see the retained receipt. They also passed on Windows Node26.15.1. Deliberately changing `NumpadEnter` to return `Space` makes the exact new Node command exit1 at its existing keyboard assertion; the runtime source is restored byte for byte.

The exact entry points ran from a Linux-native export on Ubuntu24.04 WSL, with lavapipe, dummy audio, two workers and a separate empty compiler/package cache for each positive part. Native libraries and the checksum-verified Blood0.0.30 toolchain were prepared as in the workflow. No desktop input or speaker audio was used.

| Exact workflow command | Cold seconds | Result |
|---|---:|---|
| `sh docs/design/verify.sh --part authoring-live` | 297.10 | 52/52 live tests, dynamically discovered from 11 files |
| `sh docs/design/verify.sh --part authoring-build` | 289.40 | tool-only edit, Save, reopen, ordinary replay and FX snapshot restore |
| `sh docs/design/verify.sh --part proof-inspector` | 269.71 | release build/run, generated-copy checks and frame-layer migration |

Both added jobs are below the six-minute local split threshold; their ten-minute GitHub limits stay in place. These are command times after native-library/toolchain preparation, not hosted-runner guarantees. A prior cold live run took165.46s; other workers may affect workstation timings. The conservative latest measurement is reported above.

The two deliberate faults each made its owning command red after successful compilation:

| Fault | Owning part | Exit | Assertion reached |
|---|---|---:|---|
| Replace the real `levels_request(... .Save, ...)` with a board message, swallowing Save | `authoring-live` | 1 | `painting_live_tests.blood:76`, expected one Save request but got zero (51 passed, 1 failed, 0 refused) |
| Clear `input.edits` in real `sack.replay` before `run_input` | `authoring-build` | 1 | ordinary Hopper replay `compat/main.blood:24`: replayed dump differs from the saved compatibility dump; game exits101 |

The first fault took22.99s and the second24.37s with their positive-run caches. A `finally` block restored each fault source byte for byte; the retained SHA-256 values match the untouched worktree too. The one-off collector initially omitted the standalone `assertion_failed` spelling, so its final classification was checked against the retained log without repeating the unchanged workflow runs.

[Linux receipts](authoring-ci/linux.json), the [Node24 archive receipt](authoring-ci/node24-archive.json) and the [keyboard fault receipt](authoring-ci/web-unit-fault.json) keep the numbers; the raw logs stay out of the repository. Hosted GitHub execution and full repository verification remain pending.
