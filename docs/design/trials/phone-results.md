# Restricted browser device

This is Edge device emulation, not an Android or iPhone run. Each case opens a
fresh isolated muted browser, at 390 by 844 CSS points and device-pixel ratio 2,
with five touch points enabled. The actual device reports four writable
textures, 32 colour-attachment bytes and eight storage buffers per stage. Its
only enabled feature is the implicit `core-features-and-limits` marker.

`node tools/web/phone-prove.mjs CASES.json OUTPUT` serves existing deliveries,
asserts the actual request, features and limits, waits for a complete submitted
game picture, rejects GPU/runtime errors and unexpected problems, and saves
PNG pictures plus `phone.json`. The case file is an array of objects with
`name`, absolute `delivery`, optional `front` page and `allowedProblems` words.
The first five cases are the two fresh generated starters, their title menu,
`web_lamps_check`, and `web_ground_check`. Starter/menu results here cover the
title, not a touch-only playthrough or interaction with settings.

| Case | Initial restricted result | Result after repair |
|---|---|---|
| 2D starter | Complete title | Complete title, no problems |
| 3D starter | 36-byte solid pass exceeds 32; Film requests an optional target | Complete title, named split-pass and Film-format notes |
| Menus | Complete title | Complete title, no problems |
| Lamps | RG32Float table rejects a filtering texture layout | Complete two-room scene, no problems |
| Terrain | Solid/Film failures affect ordinary models beside terrain | Complete textured terrain, named split-pass and Film-format notes |

The original failures are negative cases, not simulated feature flags on a
larger device. The device actually refused their resources/bindings. The
post-repair run passed four cases; a second lamps run passed after its numeric
loads were repaired. These reports and pictures remain in the trial scratch
folder. First-picture times are incidental under shared workstation load and
are not phone performance measurements.

The low-budget solid path keeps surface, albedo, motion, depth, HDR and ambient
data. It uses separate surface and light passes. Film substitutes RGBA16Float
for packed RG11B10Float. Full Dynamic preparation is skipped below six writable
textures, matching its existing named basic-light fallback. The host now reports
enabled optional format features, including for native WebGPU. Its old first
ten ABI words are unchanged. Lamp WGSL uses sampler-free integer loads for
numeric tables at the same texel centres.

All 70 existing native render shader constants and 26 existing native lamp
constants are byte-identical to the base. All 35 existing render WGSL registry
entries are unchanged; four split-pass entries were added. The full-limit
render factories and ordinary browser request are retained. These source and
payload checks are not a substitute for the final desktop picture comparison.

Focused regressions reject oversized pass specifications and optional Film
targets, then prepare and draw through the repaired paths. The split-pass test
was demonstrated failing before the repair. Baseline request and enabled-feature
reporting have Node regressions; the request test was demonstrated red first.
Full package tests passed: render 155/155, lens 48/48, light 68/68, light2 22/22,
wgpu 10/10 and web 11/11. All 55 Node web tests passed. The final phone task
gates remain for the later pieces. Full verification waits for CI.

Sizing, safe areas, visible thumb controls, touch-only completion, tab discard,
and the final weight study remain separate pieces of this trial. No physical
keyboard, thermal, memory-pressure or battery claim follows from emulation.
