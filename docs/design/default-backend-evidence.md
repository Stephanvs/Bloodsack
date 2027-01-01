# Evidence for the default desktop backend decision

This accompanies [the one-page recommendation](default-backend.md). The default is unchanged. The Windows comparison uses a frozen copy of `1956a7b961d7d8804a2f452d7e881d64f64a55f7672aa13c57cf2b099ce39b96`; `engine/platform` and `engine/vulkan` are byte-identical between that revision and the CI comparison base `6d8c3eb7886911f118ecbe4e58f604d997717bd5018be040c1792da06f2ed9b3`. Example-only provider injection uses `engine/vulkan/everywhere.py`'s `named` and dependency helpers. No default selection is changed.

## Picture checks

The first-light and gallery capture wrappers use their existing reference images and tolerances. Backend identity is checked, and native fallback cannot silently turn a native comparison into an SDL comparison. Both wrappers passed on Windows through SDL Vulkan and native Vulkan. The eight gallery scenes are byte-identical between those backends. At 480 by 270, first-light differs in 5,698 RGB channels, by at most 4 of 255, with mean absolute RGB error 0.01595422 and no pixel over the existing six-byte threshold. All nine pictures pass their original reference checks.

Linux CI run `53063995304` repeats these captures on lavapipe and saves all nine read-backs per backend with logs and results. All eight gallery pictures are byte-identical between native and SDL, and pass their references. First-light native versus SDL has a maximum RGB difference of 3, mean absolute RGB error 0.02237397 and zero pixels over 6. Both pictures miss the Windows hardware golden at exactly 427 of 129,600 pixels over 6, with maximum difference 14; their respective mean errors are 0.42448817 and 0.42408951. The comparison initially failed because it required that hardware golden on Linux too. Commit `4dbffcc0c58980d51f1ea039f658df5c380e04225eb5d13e3cc536b9a5b7cc2e` keeps the existing `NEAR = 6` and `MISSES = 1` per thousand, compares first-light against SDL from the same run and retains the golden on Windows. The corrected CI run is pending.

The small first-light pair differences lie mostly in the spark ring rather than the textured cube. Its compute shader uses atomic append to compact 6,000 sparks, then adds their colour into an eight-bit sRGB multisampled target. Order and rounding in repeated blends are the likely explanation; there is no random glow effect whose seed can be fixed. The shared hardware-golden misses include the textured cube, consistent with software versus hardware filtering, sampling and resolve. This is source and spatial evidence, not a Linux isolation run proving a unique cause. The image limits are unchanged.

Linux: tested in CI on a software card, no real card, no window manager. Xvfb provides the virtual X11 display without a desktop window manager. No Linux performance, hardware selection or visible Wayland presentation claim follows from those pictures.

The startup smoke is prepared to reproduce the missing-loader defect: a Linux executable containing native Vulkan has an ELF dependency on `libvulkan.so.1`. It cannot reach `main`, even for a branch that opens no GPU, when that loader is absent. The test is strict by default. CI temporarily opts into that exact known failure; a crash, another missing library or an incomplete check still fails. Once the dependency is fixed, the temporary flag itself fails until removed. Library isolation is restricted to disposable GitHub Linux runners and restores the system loader afterward. The first Linux lane skipped this smoke after its picture step failed. The repaired workflow runs it even after a picture failure. It ran on `d4e2167e`, in [run 53072491208](https://github.com/Stephanvs/Bloodsack/actions/runs/53072491208): the picture comparison passed, and the program without a loader failed in exactly the known way. No such isolation or permission change ran on the development machine.

The final Windows matrix passes 487 checks in each backend mode, plus eight generated-starter gameplay cases. Four-scene measurements and their limits are recorded below; the earlier overlapping timing batch contributes no number.

## What a player meets

| Case | Evidence | What remains unproven |
|---|---|---|
| Vsync on and off | Native real-card regression presents five images at each of two sizes, detaches and reattaches, with each vsync setting. `window_tests.blood` checks FIFO versus immediate/mailbox selection. | Hidden presentation is not a measurement of visible refresh cadence, latency or tearing. |
| Resize | The same hidden-window native regression checks 320 by 200 and 400 by 240 drawable sizes. Host loss/recovery fixtures also resize. | Interactive dragging, high-DPI transitions and a real compositor under load. |
| Minimise and restore | Native surface acquisition returns no picture at zero extent; the host caps unshown frames to 60 Hz. Surface loss/out-of-date/suboptimal results are exercised by the pretended Vulkan. | Physical minimisation on each window system and vendor, including CPU/power use and acquire latency. |
| Alt-tab and focus | SDL events translate focus gain/loss for the shared host; games can pause while unfocused. | Physical focus changes, sticky input and compositor transitions. No keys or focus were sent to the owner's desktop. |
| Fullscreen | The shared host delegates borderless fullscreen to SDL. Game/menu tests exercise the requested fullscreen state. | Actual fullscreen transitions, display modes and restoration on Windows, X11 and Wayland. |
| Several monitors | The host queries the window's current display for pacing and drawable pixels for rendering; native swapchains are rebuilt after size changes. | Moving a live game across monitors, mixed refresh/DPI, adapters and hot-plug. |
| HDR monitor | Native picks only eight-bit sRGB/UNORM formats in `SRGB_NONLINEAR`. SDL also requests SDR or SDR-linear composition. | Neither path is an HDR output implementation. SDR colour on an HDR-enabled desktop and monitor changes need physical comparison. |
| Sleep and wake | Native renews lost surfaces and swapchains. Actual device loss enters the shared host's recovery route. | OS suspend/resume and screen-off/wake on physical systems. |
| Lost device | Native tests inject three losses and compare final pictures. The host retains the game world, reopens and reloads graphics, tries native alone for one third of its patience, then permits SDL. Default patience is ten seconds. | Physical driver removal/reset is not forced. Recovery can visibly pause the picture for seconds. |
| Missing loader or unsuitable driver | Runtime loading plus explicit version/feature checks can produce a named failure, then an SDL attempt at startup. Injected-loader tests and pretended-machine tests cover missing loaders, Vulkan versions, shader features and allocation failures. | The strict Linux loader-absence check passed in CI on `e3f9373f`, in [run 53090925074](https://github.com/Stephanvs/Bloodsack/actions/runs/53090925074). Linux SDL also needs a Vulkan loader to draw. |
| Old or laptop card | Code requires Vulkan 1.3, a graphics/compute/present queue, 16-bit shader arithmetic and storage-image read/write without a named format. The selection fix checks the complete required feature set on every adapter before ranking eligible ones. Pretended-driver tests cover incomplete discrete plus capable integrated, old hardware plus software, software alone, and a named best-card refusal. With `or_sdl: true`, CPU and virtual adapters now leave SDL a chance to find hardware; explicit Vulkan requests still allow lavapipe. | No old, integrated, AMD or Intel physical card was tested in this assessment. The simulated SDL fallback verifies routing and `gpu_note`, not hardware discovery by SDL on a real mixed-adapter machine. |
| Overlay, capture and streaming programs | No integration claim. Native command labels and validation diagnostics are available for development. | Steam/Discord/vendor overlays, OBS, capture hooks and injected layers have not been tested. |

The full native package's real-card and pretended-machine tests passed in the frozen Windows run; the package summary distinguishes its one Linux-only skipped case. Pretended results establish handling of supplied errors, not the physical desktop scenarios above. The Vulkan validation layer was not used. No new graphics-driver event appeared during the completed checks so far.

The separate selection repair, `bf0e8933361e2acc2da333bde282a9c3f2f79b54c3e89c2d418c8b9ac91f3181`, reported Vulkan 66/66 with one Linux-only skip, but seven real-card tests returned before doing their work because the GPU opt-in was absent. The exercised count was 59, with seven unrequested cases and one target skip. Platform passed 149/149 with six Linux-only skips. Each changed package ran once after the fixes were restored. All three new selection regressions fail when feature filtering and the software policy are deliberately disabled. The software-fallback regression also independently fails when only its hardware policy is broken. These tests use a pretended Vulkan and a simulated SDL destination, not a physical mixed-adapter machine. Explicit CLI and environment requests are checked separately in the platform package.

Runner follow-up `9c3b3e09bbb83de1ca95ce41c1e7b97a2fe2b806750f83a80145910f545c0552` clears `BLOODSACK_GPU` for the backend's own policy tests, which choose native themselves; the override remains for example pictures. That also stopped the seven guarded real-card tests from requesting graphics. They now report skipped when unrequested, and the runner supplies `BLOODSACK_TEST_VULKAN=1` independently of backend selection. The affected cases are the three presentation/recovery tests in `card_tests.blood`, the two indirect diagnostic/label tests in `guarded_tests.blood`, and the two loss/step tests in `loss_tests.blood`. All seven passed with the new marker, no skips or refusals, on Windows against the runtime-loader working tree based on `77fb3025712fb3bac7126d3576d915e6a5623913e30cd8a4ff8db2740ca82ed5`. These results do not alter the 487-check example matrix, which contains no engine-package tests. The frozen 63-check native package run explicitly requested Vulkan, so its physical tests were requested. The CI image-limit regression passes 2/2 and detects a deliberately loosened threshold. No default-backend setting changed in these repairs.

The runtime-loader change was then rebased onto `c4562d52d84f84dcbd42d8fc8c829d02b081f71d9b0eb34a3f55fd1877205b06`, including its new pipeline worker. Windows Vulkan passed 73/73 with one Linux-only skip; this includes the two new worker cases and five injected loader cases. Without the GPU marker, all nine physical cases report zero passes and nine skips. The tool package passed 125/125 with one Linux-only skip. Four injected loader mutations, the runner marker, an omitted generated binding and a weakened startup classifier were each caught. An external game probe built, started without graphics and had no Vulkan DLL import. These checks do not hide a system library on Windows. The strict Linux loader-absence check no longer accepts the old link dependency as success. It passed in CI on `e3f9373f`, in [run 53090925074](https://github.com/Stephanvs/Bloodsack/actions/runs/53090925074).

## Vulkan dispatch cost

The runtime loader first used a mutex and command/device searches for every call. The final implementation copies the immutable device functions into the Card once. Device and recording calls require that record explicitly and index it directly; there is no locked fallback in a hot forwarder. Command and queue ownership maps are gone. Opening, instance discovery, explicit table retrieval and lifetime cleanup retain their locks. The two-device fake exercises two cached records, and a source regression refuses mutexes or owner searches in device forwarders.

The same street and Harbour fixtures and benchmark source used above ran at 1920 by 1080. Each variant has two ten-second runs per scene, with 32 warm-up frames. Two protected card turns alternated baseline and candidate, reversing the variant order in the second repetition: linked versus locked in the first turn, linked versus cached in the second. Turns lasted 100.2 and 96.3 seconds. This worker ran no correctness GPU work or compilation alongside either turn. CPU recording includes command creation and submission and excludes the following GPU wait and UI lending. The [machine-readable results](vulkan-dispatch-cost.json) retain per-run frame counts, median/p95/p99, executable hashes and raw-evidence hashes; 54,182 timed frames contributed.

| Dispatch | Street median CPU ms, repetitions 0 and 1 | Harbour median CPU ms, repetitions 0 and 1 | Paired CPU change, street / harbour |
|---|---|---|---|
| Linked loader, `c4562d52` | Before: 1.454600, 1.397700; after: 1.888200, 1.551100 | Before: 0.419650, 0.474250; after: 0.435750, 0.455150 | Reference |
| Runtime loader with mutex and searches, `73849c1f` | 1.454150, 1.418200 | 0.451000, 0.513700 | +0.72% / +7.89% |
| Runtime loader with cached device functions | 1.726650, 1.432300 | 0.418500, 0.464800 | -8.11% / -0.92% |

Percent changes are means of the two paired per-repetition median ratios, rather than a ratio against the earlier turn. Absolute baseline timing changed materially between turns. Two repetitions describe these runs, not a significance test or a universal speed claim. In particular Harbour's cached repetitions straddle its baseline. The structural removal of the extra hot-path lock and searches holds independently of those timings. Pictures and rendering settings are unchanged; these measurements are offscreen and establish no presentation result. SDL remains the default.

After cached dispatch and the fault mutations were restored, the Vulkan package again passed 73/73 with one Linux-only skip. Its five injected loader cases include two live cached device tables. Four lifetime/routing/cleanup mutations failed running tests, and an isolated source regression caught a mutex added to `bind_pipeline`. The measured benchmark's normalized Vulkan source digest matches the Blood files in `e27c9424654fb41a3d8ee65b970690509e7f67ebfd270edd5044fbc4a47d2162`, before the allocation retry below. Its PE imports contain no Vulkan DLL. The unused Windows import library, export definition and source note were removed, together with the old light-profile copy of the Vulkan vendor folder.

## Selection, fallback and packaging

`platform.Native` currently contains the SDL platform plus the standard rendering layers. `vulkan.Backend` is an additional provider. The backend package depends on `platform`; adding the reverse manifest dependency would form a package cycle. A higher desktop bundle over both, or moving their shared interface below both packages, is needed before `platform.Native` itself can carry it. Native indirect FFI is currently permitted only when the package is part of the game's workspace; `sack add vulkan` follows that model.

`platform.open_gpu` and `open_for_window` can fall back before a game starts when native opening or attachment fails. The desktop host now extends that one SDL attempt through initial renderer, shader and resource creation. A failed initial scene is retried using the same scene, without advancing the game again or repeating saves, sound, captions or input. Pipeline work is joined and unpublished results are drained before the old GPU closes. Pending image/model requests survive the handover; completed assets are requested again. SDL keeps its existing on-demand pipeline policy. `gpu_note` records the cause and the host prints one developer log line.

Explicit Vulkan requests, a missing backend package and initial device loss retain their original routes. An SDL setup failure ends the attempt, including device loss during its constructor or retried scene. Once a complete picture and its First/Later preparation are ready, ordinary later drawing errors remain errors. This is initial-setup fallback, not an arbitrary mid-game backend switch.

The host regression uses the real renderer, bookkeeping and file readers with two memory-only GPUs. Its baseline and four supplied resource/renderer/shader failures compare the full game snapshot, final picture and final-device pass contents, with exactly one replacement, one log line and no leaks or driver faults. Its negative cases exercise explicit requests, failure on both devices, and a resource failure after completed startup. Separate supplied SDL losses cover construction and the retried scene. These establish handling of supplied failures; no physical memory exhaustion or invisible visible-window handover was tested.

In a visible game, device loss retains CPU game state and rebuilds the stage; it is not invisible. Native receives the first third of the ten-second recovery budget, then SDL can be tried. Both can still fail, and the final diagnostic asks the player to restart. Existing recovery tests compare state and final pictures after injected losses, including resize and loading.

Native memory is pooled in 64 MiB blocks, separately by memory kind and image/buffer class. Fully empty ordinary blocks remain cached until the device closes. Small games can therefore reserve substantially more memory than their resources require. When host or device memory refuses a full block, a small resource now retries once at its aligned size. Mapping, free gaps and release use that actual smaller extent; an empty smaller block is returned. Already-exact large allocations, device loss and a second refusal do not retry. The normal pool size and the frozen commitment measurements below are unchanged.

Four memory-only regressions exercise host/device refusal, a 313-byte resource aligned to 512 bytes, mapping of that full extent, double refusal, large allocations, device loss and cleanup after mapping or image-view creation fails. An image and its views are destroyed before returning their smaller allocation. The existing failure sweep continues past recovered allocations, so a successful retry cannot hide later cleanup failures. No real card was filled for this check.

Twelve deliberate mutation/test pairs fail running tests with zero compiler refusals: six cover constructor/scene fallback, explicit policy, terminal SDL failures and completed startup; six cover retry size/alignment, mapped extent, map failure cleanup, device-loss refusal and image-before-memory cleanup. Every mutation restores the original source before the final package runs. A Linux-target IR build of `first_use.main` emits 171 shards without foreign-target refusals; this checks compilation only, not Linux linking or runtime loader absence.

After the final fixes and source restoration, the Windows platform package passes 165/165 with six Linux-only skips, and Vulkan passes 77/77 with one Linux-only skip. Each final package run occurs once on the final source, with zero failures or compiler refusals. Vulkan explicitly enables all nine physical-driver cases. The new fallback and low-memory fixtures use memory-only drivers; the physical tests do not force allocation exhaustion. The API documentation check and diff checks pass. Linux runtime evidence for these changes remains pending CI.

## Program size

Windows release builds use the actual `FLAT`/`DEEP` and `PAGES` template bodies from `tools/sack/first_game.blood`. Their entry bodies are in small root CLI packages, with only the world type qualified, because the benchmark also imports the starter worlds and Blood refuses a shared package's `main` as an entry. Each native variant adds the Vulkan manifest dependency and `vulkan.Backend` provider. It does not change the default backend or gameplay. The unused benchmark texture helper is identical in each pair.

| Starter | SDL executable, bytes | With native Vulkan, bytes | Addition |
|---|---:|---:|---:|
| 2D | 8,720,384 | 9,120,256 | 399,872 (4.59%) |
| 3D | 8,751,616 | 9,174,528 | 422,912 (4.83%) |

The same 2,876,416-byte SDL DLL is needed in both variants. No Vulkan driver is bundled. These are executable payloads, not ZIP sizes; assets and standard runtime dependencies are unchanged. The starter template and its generated star texture agree with the frozen source, despite unrelated later changes in `tools/sack/make.blood`.

## Windows 1080p measurements

The [structured samples and counts](default-backend-data.json) contain all 24 run summaries, frame counts, quantiles, startup markers, process/GPU memory peaks, picture differences and source/program hashes. One RTX 3090 drew 317,379 frames in two ten-second intervals per backend and scene. Each scene used the same carrier build for both repetitions and every backend. Order was D3D12 / SDL Vulkan / native, then SDL Vulkan / native / D3D12. Four valid `card.py` turns held the GPU timing lock; none overlapped this assessment's correctness jobs. Driver and file caches were left intact. These are not clean-install cold-launch numbers.

The actual starter templates were replayed for five steps, Enter, then 120 steps. Harbour used its own game and files, 25 steps, Enter and 120 steps. Street is `light_check.street(1000)` with dynamic-light resting disabled. The resulting world picture and UI were frozen; models and images were loaded through the normal renderer. Game fixtures use their normal screen provider; street has no UI. The benchmark uses exact rendering, a 1920 by 1080 sRGB target, 32 warm-up frames and a wait after each frame. It opens no presentation window and uses dummy audio. Simulation, UI lending and presentation are outside the measured CPU phase. Native timestamp recording is enabled; reading its results is outside the completed-frame interval.

The CPU value is elapsed recording and submission time, not thread CPU utilisation. Completed-frame time continues through the GPU wait. Table medians average the two run medians. Worst is the largest completed-frame sample across their twenty measured seconds. SDL has no exact GPU clocks: its GPU estimate, also used on native for comparison, repeats eight steady passes, subtracts an empty submission and takes seven samples per run. It excludes tables made once; it is not an exact full-frame timestamp. Native exact timestamps are separate.

| Scene | Backend | CPU phase ms | Completed ms | GPU estimate ms | Exact GPU ms | Worst completed ms |
|---|---|---:|---:|---:|---:|---:|
| 2D starter | SDL D3D12 | 0.142 | 0.302 | 0.087 | n/a | 15.493 |
| 2D starter | SDL Vulkan | 0.136 | 0.274 | 0.048 | n/a | 13.401 |
| 2D starter | Native Vulkan | 0.092 | 0.188 | 0.028 | 0.0196 | 11.623 |
| 3D starter | SDL D3D12 | 0.466 | 1.345 | 0.839 | n/a | 9.746 |
| 3D starter | SDL Vulkan | 0.593 | 1.371 | 0.709 | n/a | 3.870 |
| 3D starter | Native Vulkan | 0.333 | 1.095 | 0.714 | 0.6828 | 15.079 |
| Street, 1,000 | SDL D3D12 | 1.593 | 8.159 | 6.580 | n/a | 10.813 |
| Street, 1,000 | SDL Vulkan | 1.792 | 8.151 | 6.289 | n/a | 28.134 |
| Street, 1,000 | Native Vulkan | 1.233 | 7.658 | 6.395 | 6.2421 | 16.705 |
| Harbour | SDL D3D12 | 0.519 | 1.837 | 1.272 | n/a | 5.875 |
| Harbour | SDL Vulkan | 0.493 | 1.754 | 1.174 | n/a | 94.647 |
| Harbour | Native Vulkan | 0.321 | 1.588 | 1.238 | 1.1804 | 3.968 |

The machine remained busy: per-run median overall CPU use ranged from 2.8% to 31.9%, with brief samples up to 100%. No outlier was discarded. SDL Vulkan's Harbour maximum was 94.647 ms in one run and 4.290 ms in the other. Native street's maxima were 15.781 and 16.705 ms. Neither a shader fault nor a backend-specific cause is established by those isolated long frames. The final post-timing System-log query found zero new graphics-driver events across this assessment. No Vulkan validation layer was used.

### First picture

Graphics time starts after platform initialisation and fixture replay. It includes opening the GPU/renderer, uploading assets and completing the first frame. The external process-to-marker value also includes process and platform startup, fixture preparation and the stdout reader's scheduling. These describe the measured gameplay frame, not a cold visible title-screen launch. Each cell retains both repetitions in milliseconds rather than concealing startup spread in an average.

| Scene | Backend | Graphics to first frame ms | Process to frame marker ms |
|---|---|---:|---:|
| 2D starter | SDL D3D12 | 1041.1 / 566.9 | 1130.8 / 615.4 |
| 2D starter | SDL Vulkan | 332.6 / 303.9 | 403.9 / 367.7 |
| 2D starter | Native Vulkan | 333.2 / 334.9 | 401.0 / 397.8 |
| 3D starter | SDL D3D12 | 2077.5 / 966.6 | 2127.6 / 1062.9 |
| 3D starter | SDL Vulkan | 1278.8 / 326.9 | 1336.0 / 392.7 |
| 3D starter | Native Vulkan | 227.6 / 408.2 | 293.3 / 472.2 |
| Street, 1,000 | SDL D3D12 | 1206.5 / 1238.8 | 1287.0 / 1287.3 |
| Street, 1,000 | SDL Vulkan | 3931.7 / 537.8 | 3974.9 / 606.4 |
| Street, 1,000 | Native Vulkan | 496.8 / 446.5 | 536.4 / 481.9 |
| Harbour | SDL D3D12 | 1002.9 / 826.7 | 1110.4 / 919.3 |
| Harbour | SDL Vulkan | 337.2 / 277.6 | 416.2 / 372.5 |
| Harbour | Native Vulkan | 302.1 / 256.8 | 397.7 / 334.7 |

### Memory

The same carrier contains all four fixtures; the standalone starter payloads are measured separately above. Every 100 ms the monitor samples only that child process's private commit, working set and WDDM process-memory counters. These peaks include graphics setup, warm-up, rendering and measurement overhead. Working set uses the OS high-water mark. Private and WDDM values are sampled maxima, so brief transient peaks may be missed. GPU commitment is allocated memory, not proof of physical VRAM residency. Dedicated and shared peaks need not occur at the same instant. Values are MiB, with the larger peak from the two repetitions.

| Scene | Backend | Working set | Private commit | GPU dedicated | GPU shared | GPU total committed |
|---|---|---:|---:|---:|---:|---:|
| 2D starter | SDL D3D12 | 101.3 | 209.3 | 41.3 | 28.6 | 69.9 |
| 2D starter | SDL Vulkan | 83.2 | 240.8 | 168.9 | 25.6 | 194.6 |
| 2D starter | Native Vulkan | 271.9 | 399.5 | 149.6 | 159.4 | 309.0 |
| 3D starter | SDL D3D12 | 178.6 | 527.6 | 325.9 | 35.7 | 361.7 |
| 3D starter | SDL Vulkan | 158.7 | 551.7 | 434.8 | 26.6 | 461.5 |
| 3D starter | Native Vulkan | 321.3 | 761.5 | 459.5 | 161.4 | 621.0 |
| Street, 1,000 | SDL D3D12 | 151.2 | 929.9 | 758.1 | 45.9 | 786.9 |
| Street, 1,000 | SDL Vulkan | 219.0 | 917.9 | 726.7 | 44.7 | 753.3 |
| Street, 1,000 | Native Vulkan | 360.1 | 1134.5 | 761.4 | 164.4 | 925.9 |
| Harbour | SDL D3D12 | 127.3 | 503.5 | 359.6 | 35.8 | 395.4 |
| Harbour | SDL Vulkan | 143.0 | 558.3 | 434.8 | 26.7 | 461.6 |
| Harbour | Native Vulkan | 308.4 | 751.2 | 459.6 | 163.4 | 623.0 |

Native reduces CPU recording in these cases. Its GPU estimate is close to SDL Vulkan in the heavier scenes, so an exact-clock or hardware-ray feature is a reason to opt in, not evidence that every game gets a large GPU gain. The small 2D case commits 309.0 MiB on native versus 69.9 on SDL D3D12 and a sampled peak of 194.6 on SDL Vulkan. Code review establishes the 64 MiB pool floor; it does not attribute every extra byte to that allocator.

### Pictures of the timed frames

Read-backs are taken after the same 32 warm-up frames and before each timed interval. The final repetition's uncompressed RGBA read-backs were compared at 1920 by 1080. The 2D starter is byte-identical on all three backends. Native and SDL Vulkan are also byte-identical for the 3D starter and Harbour. Against D3D12, both Vulkan paths have the same 968 changed 3D-starter pixels, maximum RGB difference 2, and the same 7,787 changed Harbour pixels, maximum difference 9; only three Harbour pixels differ by more than 6. Alpha is identical in every pair.

Street is the exception to byte equality:

| Pair | Changed RGB pixels | Pixels over 6 | Mean RGB error | Maximum RGB difference |
|---|---:|---:|---:|---:|
| SDL Vulkan versus SDL D3D12 | 232,056 | 279 | 0.04588445 | 82 |
| Native Vulkan versus SDL D3D12 | 229,097 | 290 | 0.04550588 | 82 |
| Native Vulkan versus SDL Vulkan | 98,659 | 126 | 0.01887619 | 63 |

All pairs contain 2,073,600 pixels. The existing dynamic-light test explicitly notes that compiler rounding can change subsequent random sample choices; its HDR comparison bounds remain unchanged and all 70 light-check tests pass in both modes. The additional 1080p LDR differences are reported directly, not presented as an HDR gate or silently declared identical. No unique cause of the sparse street differences was isolated in this assessment.

## Existing package matrix

The frozen source uses the provider/dependency injection from `engine/vulkan/everywhere.py`. Native mode sets `BLOODSACK_GPU=vulkan`; SDL mode removes it. Explicit D3D12 controls remain in both modes. Existing assertions and tolerances are unchanged; these totals include CPU-only cases and D3D12 controls, not one GPU picture per test. Saved-image captures and the measurements enforce backend identity and disallow fallback. The original package helpers retain their own identity checks. Separate WebGPU-backend comparisons, the GPU-filling examples and audible playback are excluded.

| Package | SDL passed | Native override passed |
|---|---:|---:|
| `examples/air_check` | 14 | 14 |
| `examples/asset_card` | 3 | 3 |
| `examples/far_check` | 4 | 4 |
| `examples/first_light` | 8 | 8 |
| `examples/gallery` | 28 | 28 |
| `examples/gpu_check` | 24 | 24 |
| `examples/gui_check` | 39 | 39 |
| `examples/harbour` | 18 | 18 |
| `examples/lens_check` | 19 | 19 |
| `examples/levels_check` | 10 | 10 |
| `examples/light2_check` | 41 | 41 |
| `examples/light_check` | 70 | 70 |
| `examples/liquid_check` | 4 | 4 |
| `examples/nav_check` | 37 | 37 |
| `examples/paths_check` | 20 | 20 |
| `examples/rays_check` | 18 | 18 |
| `examples/sky_check` | 27 | 27 |
| `examples/swarm` | 18 | 18 |
| `examples/vfx_check` | 41 | 41 |
| `examples/vgeo_check` | 32 | 32 |
| `examples/views_check` | 12 | 12 |

Total: 487 passing checks per backend override, with no unexpected final failure or refusal. Each generated starter additionally passes its original four headless gameplay tests; those eight cases are backend-independent. The frozen Vulkan package passes 63 checks with one Linux-only skip. The selection repair's separately tested 66-check Vulkan and 149-check platform results are described above. Compiler warm-up uses an invalid backend selector to avoid graphics, as the existing runner does; its expected preparation failures are not counted as backend results. A fixture manifest refusal and an uninitialised UI in the initial street harness were corrected before the final results. The earlier overlapping 2D timing batch is excluded.
