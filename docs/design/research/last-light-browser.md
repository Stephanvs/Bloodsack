# Last light in the browser

The game now builds through ordinary `sack build examples/last_light
--web`, with shared game code for desktop and browser. The [example
README](../../../examples/last_light/README.md) describes the crossing and
controls. Full repository verification remains pending CI; this report covers
the targeted proofs requested for this port.

## Play, save and recovery

The [input proof](last-light-browser/play.json) uses actual CDP keyboard and
touch events and ordinary standard-pad polling. Route steering reads the
player position and changes input; it never edits game state. Each input
starts at a painted title, wins by feeding all three beacons, reloads the
persisted best time, returns through the restored run's visible page controls,
then starts a new crossing and reaches the actual timeout loss.

| Input | Winning crossing | Timeout loss | Score after reload | Playing device loss |
|---|---:|---:|---|---|
| Keyboard | 10.616676 s | 180.00017 s | Preserved | World and clock unchanged |
| Standard pad polling | 10.283348 s | 180.00017 s | Preserved | World and clock unchanged |
| Emulated touch | 10.36668 s | 180.00017 s | Preserved | World and clock unchanged |

Pad uses a `navigator.getGamepads` fixture, not physical hardware. Its browser
audio activation and restored-run page use actual mouse gestures; every game
action remains pad input. Touch is browser emulation, not a physical phone.
The browser is isolated and muted. Each run mixes 119,520 finite audio samples,
119,514 nonzero, peak 0.5, with a running AudioContext and output gain zero.
These are sample checks, not a listening test.

![Painted title](last-light-browser/keyboard-title.png)
![Winning crossing](last-light-browser/keyboard-win.png)
![Timeout loss](last-light-browser/touch-lose.png)

Explicit widget inspection needed one independent repair: `aloud: .Never`
previously disabled painted descriptions even for an observer. The host now
asks for them when explicitly observing, in frames and redraws, without
enabling speech or requesting them during ordinary play. The
[regression](last-light-browser/widgets-never.json) returns six title controls,
no spoken text, and unchanged world/time after redraw. All ten existing focused
browser regressions pass.

## Matching pictures at 720p

The hidden native helper stages the actual game at 0, 30, 90 and 170 crossing
seconds, fuels one beacon and writes ordinary engine snapshots. Edge restores
them through `sack_web_continue`, at native scene quality and 1280 x 720. Both
hosts then take 180 full zero-time frames and 30 fixed steps, using the same
caption band. These picture runs make no timing claim.

Browser loading draws plain frames before the full sky prepares. That changes
the temporal antialiasing phase even though the game clock and unjittered
camera match. The proof observes the first full camera frame and starts the
native reference at the same renderer frame origin; atmosphere history still
starts at zero on both. This reduces the first day comparison from 2,840 pixels
over 6/255 to 35, without changing the preset acceptance limit of 921 pixels
(one in 1,000). Native Direct3D12 is the reference.

| Scene | Full max difference | Full pixels over 6/255 | Core max difference | Core pixels over 6/255 |
|---|---:|---:|---:|---:|
| Day | 34/255 | 35 | 7/255 | 3 |
| Rain | 17/255 | 33 | 12/255 | 3 |
| Dusk | 21/255 | 26 | 12/255 | 2 |
| Night | 22/255 | 26 | 6/255 | 0 |

The [full results](last-light-browser/pictures-full.json) have no game problems
or GPU errors. The [core results](last-light-browser/pictures-core.json) use an
actual WebGPU device with 8 storage buffers, 4 writable textures and 32 colour
bytes per sample, with no optional feature or raised limit. Outdoors draws
its full sky; Dynamic reports its expected six-writable-texture requirement
and uses basic light. The core native references deliberately select that same
fallback with logical limits; they are not a physical native core-hardware
claim. No other problem or GPU error occurs.

![Full browser night](last-light-browser/night-full-edge.png)
![Baseline browser rain](last-light-browser/rain-core-edge.png)

## Delivery and performance

Ordinary size-optimized web build on joined `d1ed5015` produces **10,483,539
WASM bytes**, **10,611,988 bytes** for the complete static folder, and
**2,921,640 bytes** with deterministic local gzip. The [file inventory and
hashes](last-light-browser/payload.json) include the static host and notices.
These compressed sizes are not a measured network transfer.

Three fresh muted Edge profiles each make a cold visit followed by a
same-profile warm HTTP-cache visit. System/driver caches are retained, and
all timing uses the shared graphics-card lock. At 1280 x 720/native quality:

| Median of three visits | Cold | Warm |
|---|---:|---:|
| First game picture | 9.763 s | 6.144 s |
| Full atmosphere | 14.164 s | 10.480 s |
| Dynamic + atmosphere + sea + effects | 17.915 s | 13.697 s |

The [six live traces](last-light-browser/startup.json) have no problems or
GPU errors after the joined graphics-progress repair (`6aefbc03`). First game
means GPU completion of a 3D game picture; it does not identify the first
HTML/loading page or the first usable title. The cold/warm timeline follows
as separate work. Startup remains the weak spot; no fast-start claim is made.

[Running-frame samples](last-light-browser/costs.json) use the RTX 3090,
120 CPU samples and 60 hardware GPU samples for each scene. Native uses
NativeVulkan because SDL does not expose hardware timestamps; the native
picture oracle above remains Direct3D12. Browser timing explicitly enables
the optional timestamp feature only in the diagnostic and reuses the joined
`frame-cost-page.mjs` timestamp ring. The baseline functional proof does not
request it.

| Scene | Native CPU median / p95 | Native GPU median / p95 | Edge CPU median / p95 | Edge GPU median / p95 |
|---|---:|---:|---:|---:|
| Day | 1.65 / 2.29 ms | 2.46 / 2.72 ms | 6.50 / 7.30 ms | 6.65 / 7.14 ms |
| Rain | 1.68 / 2.37 ms | 2.48 / 2.74 ms | 6.80 / 11.90 ms | 4.03 / 16.81 ms |
| Dusk | 2.17 / 3.76 ms | 2.46 / 2.72 ms | 4.75 / 6.50 ms | 5.49 / 6.02 ms |
| Night | 2.35 / 5.10 ms | 2.47 / 2.95 ms | 4.70 / 6.90 ms | 5.41 / 5.80 ms |

CPU is synchronous game/update/render/submission time; queue idle and query
readback are outside it. GPU intervals come from hardware timestamps around
native render commands or complete browser command submissions. They include
gaps inside those intervals, not scan-out or a pure GPU-busy counter. Device
clocks are not locked. These different backends and active background work
make this an observed running-cost comparison, not a causal backend speedup.

Every browser sample is a complete picture with direct presentation and no
synchronous pipeline creation. Optional asynchronous catalogue work continues
normally: day 3, rain 4, dusk 2, night 2 requests during the sampled windows.
Native has zero pipeline misses. The attempted wait for the entire browser
catalogue found disabled bounce/glass/ray variants still compiling after two
minutes; the startup follow-up measures and addresses that work separately.

Raw [native](last-light-browser/native-costs.json) and
[browser](last-light-browser/browser-costs.json) samples retain the actual
intervals and requests. The [interactive chart](last-light-browser/performance.html)
shows medians; the table retains p95 limits.

## Source and independent repairs

The [source record](last-light-browser/source.json) hashes all six
files before migration. Its original assets folder is empty. Geometry,
terrain, particles and sounds are defined in code; sound uses the engine's
synthesized `sack/click`, `sack/boom`, `sack/hit` and `sack/jump`. Existing font
assets retain their notices. No external model, texture, recording or music
was added. The desktop migration uses `sack.draw_meshes`, replaces the old
sea box with `liquid.Sea`, and lends that sea in both native and browser
pictures. There are zero browser-only author game lines. All twelve
headless tests passed, including the recorded win, loss, pause, rain, pool,
carrying, replay and save/relaunch cases.

Each engine blocker was repaired independently before publishing the game:

- Scenery needed retained browser handles and shader discovery through its
  helper package. A minimal learned sparks stage reproduces both omissions
  without a visible burst. Generator and retained-loan tests cover them.
- Vfx WGSL needed the native-preserving arithmetic contract, explicit atomic
  word access, derivatives before varying exits, an integer noise lattice,
  a supported weighted target, typed depth bindings and its complete fixed
  camera uniform. Native shader payloads stayed byte-identical.
- Sprite-array mipmaps and resized blits needed to visit every slice, first
  in the browser and separately in native WebGPU. The focused host proof
  checks 18 subresources; the real native Vfx consumer passes all 13 budgets.
- Scenery's live preparation needed the complete learned family to finish
  through the existing two-request scheduler. Exact manual pictures alone
  had missed this pending-pipeline failure.
- Outdoors needed a core-compatible cloud-shadow map and samplerless
  R32Float distance reads. The [Outdoors report](outdoors-browser.md) records
  core pictures, fallback and native-payload preservation.
- Speech-disabled explicit widget inspection needed the independent host
  repair described above.

The [Scenery report](scenery-browser.md) has the complete three-picture,
78-readback, 13-budget and recovery proof, 343 passing focused package tests,
payload comparison and live startup measurements. Its shader repairs and
native array repair are separate from Last light's game changes.

## Reproduce

With the pinned Blood toolchain, build the ordinary game and native helper:

```sh
sack build examples/last_light --web
blood build last_light.pictures.main -o build/last-light-pictures.exe
build/last-light-pictures.exe build/last-light-native
build/last-light-pictures.exe build/last-light-core --baseline
node tools/web/last-light-prove.mjs build/web/last_light build/last-light-input
node tools/web/last-light-pictures.mjs build/web/last_light build/last-light-native build/last-light-edge --native-exe build/last-light-pictures.exe
node tools/web/last-light-pictures.mjs build/web/last_light build/last-light-core build/last-light-edge-core --native-exe build/last-light-pictures.exe --baseline
```

The picture tool runs the hidden native helper after each browser capture to
align the reference's temporal phase. Its whole-picture tolerance is fixed.
The browser tools use the existing isolated, muted Edge harness and clean up
their private profiles and browser processes.

For timing, reserve the shared graphics-card turn and run the already-built
native helper with `--measure`. It writes new staged snapshots as well as
the native samples. Run `last-light-time.mjs DELIVERY NATIVE_FOLDER REPORT
--startup` for one cold/warm pair (use three report files for the reported
medians), and `--frames` for the four browser phases. The timestamp feature
and timing wrappers are diagnostic only. Do not mix screenshot or other GPU
functional checks into a timing turn.

Six of the 32 pictures are kept here. The others were compared and measured in the same runs;
the JSON files hold their results, and the commands above make them again.
