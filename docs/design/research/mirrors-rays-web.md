# Optional browser scene reflections

PASS for explicitly selected software scene rays in desktop Edge, including device recovery and fallback. Keep Screen as the default. This initial version waited behind loading for the optional programs. The later [live changeover](mirrors-rays-background.md) starts with Screen instead; its real measurements supersede the startup table below. Physical phones and browser steady-frame cost remain unmeasured.

The wrapper implementation is `7fadfb4a842dd1269a6d6efa3b40f461da40c1061218d50c49e2819025cf64eb`, based on `aab3b08e5410b09bf2e3d6c06c337fc651d23a0d766c9b0e41dcd6bb95b506c9`. [Exact data](mirrors-rays-web.json) records delivery hashes, source hashes, all twelve startup samples and execution counts. These measurements include the accompanying host fix for a false idle warning immediately after a long shader compilation.

```blood
lens.Camera.set_player(lens.Player { reflections: .ScreenAndRays })
```

Game-owned source naming this choice selects two browser recipe rows: retained `rays.Tracing`, then stateless `lens.SceneReflections`, after Film. Explicit `rays.Tracing` also selects them. Comments, strings, tests and engine-owned sources do not. Tracing's kept handle survives separate frame exports and recovery; the adapter owns no handle. The dependency list keeps Lens once. Plain 3D games exclude the adapter from shader roots even though it shares Lens's folder.

## First game picture before live changeover

Three paired GPU turns, with mode order Screen/Scene, Scene/Screen, Screen/Scene. Each mode gets a fresh muted headless Edge process and profile, then a warm visit in that profile. The ordinary player loop draws at 480 x 270. Values are navigation to the first game canvas submission's GPU completion, rather than the loading surface. The ray game already submits `mirror_scene_cs` in that first game picture.

Cold means a fresh browser profile with localhost HTTP cache empty. System and driver caches were not cleared, and prior validation had warmed driver caches. Warm means the next visit with HTTP max-age 3600 and the browser's caches intact. This is a shared-machine rough cost, not a network-download benchmark or a promise for another device.

| Mode | Cold median (range), seconds | Warm median (range), seconds |
|---|---:|---:|
| Screen | 3.838 (3.637 to 4.003) | 0.556 (0.540 to 0.578) |
| ScreenAndRays | 24.988 (24.608 to 25.173) | 4.962 (0.525 to 5.144) |

The warm ray range is real: one visit was fast and two were near five seconds. All twelve visits first show the page's Loading game status, then a real flat loading picture, then the game. Cold loading-picture medians are 1.229 seconds for Screen and 1.291 for Scene. In the two slow warm Scene visits the page status remains visible until the canvas loading picture, at 4.760 and 4.988 seconds. The canvas loading picture continues until the game is ready; no blank interval is substituted for shader preparation.

The cold `mirror_scene_cs` asynchronous pipeline alone takes about 22 seconds. The host now waits ten idle seconds after the last observed pending compilation before reporting an incomplete picture, giving the next player turn time to consume completed jobs. It still names a genuine idle wait.

[The later real implementation](mirrors-rays-background.md) starts with Screen while the scene pair prepares through the shared optional-pipeline API. It passes the 100 ms running-frame stop gate, first-frame history checks and pixel-identical exact captures. The table above records the earlier loading-page behaviour.

## Actual execution and recovery

The fixture places both coloured emissive sources behind the camera. A metal mirror in front sees them only through scene rays. A 120 x 70 pixel mirror region counts pixels whose brighter red/blue channel exceeds 100 and differs from the other by more than 50.

| Device | Storage textures / buffers | Coloured pixels | Actual scene dispatches | Recovery |
|---|---:|---:|---:|---|
| Full | 8 / 8 | 8,305 | 260 plus 65 scene-history | pass |
| Full limits, no optional features | 8 / 8 | 8,304 | 260 plus 65 scene-history | pass |
| Default limits, no optional features | 4 / 8 | 0 | 0 | pass |

Each profile draws 65 game frames before its picture, destroys the device, recovers it, checks the saved world is identical, then draws 32 more frames. All profiles report no host, browser or GPU errors. The full-limit no-feature profile proves this is ordinary compute traversal, without hardware ray tracing. The default profile submits only the existing Screen passes. Recovered pictures preserve the corresponding result.

| Full software rays | No optional features | Four-storage Screen fallback |
|---|---|---|
| ![Full](mirrors-rays-web-pictures/full.png) | ![Core](mirrors-rays-web-pictures/core.png) | ![Baseline](mirrors-rays-web-pictures/baseline.png) |

## Download and starter cost

The unchanged 3D starter on the base packager was 4,888,682 raw wasm bytes with 67 registry entries: the preceding desktop integration had made its unused adapter a shader root. Excluding that root reduced it to 4,750,035 bytes and 65 entries. Adding the two optional recipe rows then produced a byte-identical wasm file, SHA-256 `3c0e116bc613f480dcb6104458cf91d20e70e40118ef5cc05de68e71c679bf31`. The whole change removes 138,647 unused bytes from that base; the optional rows themselves add zero. The plain starter guard caps raw wasm at 4,800,000 bytes before any Dynamic fixture is injected.

The same small mirror fixture selects its mode through one settings value:

| Delivery | Raw wasm bytes | gzip level 6 bytes |
|---|---:|---:|
| Screen | 3,370,379 | 1,188,281 |
| ScreenAndRays | 3,675,370 | 1,277,692 |
| Added by opting in | 304,991 | 89,411 |

These are wasm sizes only. Models and host modules are the same in both deliveries. A larger scene also pays for its ray trees and uploads; this tiny fixture does not establish that cost.

## Checks and limits

The new fixture's headless world test passes. The host's fourteen tests and the browser inventory's four tests pass. All 161 sack tool tests pass, with one Linux-only test skipped. Seven deliberate faults are caught: unconditional recipe selection, an unselected shader root, a bogus stateless retained handle, detection of engine source, an immediate idle warning after compilation, suppression of actual scene dispatches, and a starter exceeding the size cap. Mutated source bytes are restored in finally.

The GPU fault still records scene bindings but suppresses their actual dispatch. It fails on the missing hidden wall, proving that registry strings alone cannot pass the picture check. The ordinary-loop startup check also requires an actual loading frame before a game frame.

The [desktop report](mirrors-rays.md) remains the evidence for frame cost, defaults, source-witness invalidation, smooth camera transitions and the accepted lighting bias. This browser fixture proves software-ray execution and recovery, not a new convergence or radiometric result. Browser frame cost, long-frame behaviour during background preparation, physical-phone performance and a broad scene matrix remain unmeasured here. Full repository verification remains pending CI.

Reproduce the fixture with [its instructions](../../../examples/web_ray_check/README.md); `rays-prove.mjs`, `rays-startup.mjs`, `rays-faults.py` and the starter guard live under `tools/web`.
