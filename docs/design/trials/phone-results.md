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
`name`, `delivery`, optional `front` page and `allowedProblems` words.
The first five cases are the two fresh generated starters, their title menu,
`web_lamps_check`, and `web_ground_check`. The 3D starter now enters Play through
actual debugger touch events and shows its ball, floor and shadow. The 2D and
menu cases here cover the title; touch-only completion remains a later piece.

| Case | Initial restricted result | Result after repair |
|---|---|---|
| 2D starter | Complete title | Complete title, no problems |
| 3D starter | 36-byte solid pass exceeds 32; Film requests an optional target | Complete gameplay picture after touch presses Play; no problems |
| Menus | Complete title | Complete title, no problems |
| Lamps | RG32Float table rejects a filtering texture layout | Complete two-room scene, no problems |
| Terrain | Solid/Film failures affect ordinary models beside terrain | Complete textured terrain |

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

Split rendering and the lossless Film format choice produce no developer
problems. The host's `deviceReport` records `splitSolid` and `filmTarget` instead.
Only the actual omitted Dynamic effects are named, once per kept light state,
including after `clear_problems`. A scene that intentionally provides only basic
lighting has no such note.

The [moving model fixture](browser-models.md) supplies a cut-out, two-sided and
mirrored geometry, an animated skin, glass, shadows, screen reflections and
temporal smoothing with motion blur. Both paths intentionally use basic light.
Frames 12, 24 and 36 use the same submitted sample counters, 13, 25 and 37.

| Movement frame | Baseline versus full budget, same RGBA16Float Film target: max RGBA | Baseline versus ordinary packed Film: max RGBA |
|---|---|---|
| 12 | 0, 0, 0, 0 | 6, 6, 6, 0 |
| 24 | 0, 0, 0, 0 | 6, 11, 8, 0 |
| 36 | 0, 0, 0, 0 | 7, 10, 10, 0 |

The same-format control is byte-identical across all 1,316,640 pixels per frame.
The packed-format differences exceed two steps in 155, 194 and 346 pixels;
the otherwise identical core-format control isolates that quantization. A
deliberately wrong split motion vector fails in 350,495, 356,669 and 344,831
pixels over two steps. The proof asserts that it really changed a served shader.
No source or delivered file is changed by the failure control.

All 70 existing native render shader constants and 26 existing native lamp
constants are byte-identical to the base. All 35 existing render WGSL registry
entries are unchanged; four split-pass entries were added. The full-limit
render factories and ordinary browser request are retained. These source and
payload checks are not a substitute for the final desktop picture comparison.

Focused regressions reject oversized pass specifications and optional Film
targets, then prepare and draw through the repaired paths. The split-pass test
was demonstrated failing before the repair. Baseline request and enabled-feature
reporting have Node regressions; the request test was demonstrated red first.
The first package checks passed: render 155/155, lens 48/48, light 68/68,
light2 22/22, wgpu 10/10 and web 11/11. The model follow-up passed web 12/12,
tool tests 145/145 with one Linux-only skip, and all 58 Node web tests. The final phone task
gates remain for the later pieces. Full verification waits for CI.

Sizing, safe areas, visible thumb controls, touch-only completion, tab discard,
and the final weight study remain separate pieces of this trial. No physical
keyboard, thermal, memory-pressure or battery claim follows from emulation.

## Review controls

The 3D starter was put in Play by actual emulated touch, rather than accepting
its title page as geometry evidence. The animated solid fixture imports five
file models and covers skinning, cut-outs, two-sided surfaces, glass, reflected
images, shadows, temporal edge smoothing and motion blur. At movement frames
12, 24 and 36 the baseline and full device produce byte-identical pixels with
the same RGBA16Float Film target. Corrupting the split motion output fails in
350,495, 356,669 and 344,831 pixels above 2/255. All effects remain enabled.

The terrain fixture's diagonal grass pattern appears on both devices at the
same 780 by 1688 pixels. The three same-format comparisons are byte-identical.
Against the ordinary packed Film target, the maximum RGBA differences are
1/1/2/0, 4/4/5/0 and 3/2/2/0, with 0, 1 and 1 pixels above 2/255. The pattern
belongs to the fixture's repeating texture.

Lossless split and Film choices are reported by the host device report, without
adding renderer problems. The genuine Dynamic lighting omission is named once;
a scene deliberately authored with basic light has no such problem.

## Window, thumbs and tab life

Fresh `sack new` and `sack new --3d` games passed the same real Edge touch flow:
Title, Play, movement, a third finger, cancellation, portrait-to-landscape
rotation, Pause, Go on, End and Again. No game state was edited to reach a page
or an ending. A mouse event hides thumb prompts; another touch restores them.
The 3D basket moved from x=0 to 1.2833334; the 2D basket to 2.8416672. Both stop
exactly after cancellation. Independent left/right ownership also has a
behavioral failure control and regression tests.

This run used 390 by 844 and 844 by 390 CSS points, DPR 3, and Edge's native
`setSafeAreaInsetsOverride`. Insets were top 32/bottom 24 upright and
left 32/right 24/bottom 16 sideways. The page menu has its own touch header,
so it cannot cover the engine's Pause button. In landscape the 3D scene drew
1182 by 477 pixels and the sharp UI/canvas 2364 by 954. Automatic selects a
smaller temporal scene and adapts toward 60 frames/second; the page menu also
offers full, balanced and power-saving scene detail. This is a choice policy,
not a claim that a phone reaches 60 frames/second.

A native frozen/active lifecycle transition keeps game time still and asks for
continuation. Headless Edge needs focus/active emulation after unfreezing to
make its target visible again; this step is part of the proof. Actual device
destruction restores a complete picture with the exact live-world dump
unchanged. A reload destroys the old wasm instance and restores the same
entities, score and tick (26 in these runs) before its first resumed step.
Audio resumes after touch with gain 0 in the muted proof. Edge grants and
releases the optional screen wake lock; refusal and late-grant races have quiet
unit cases. The engine's existing snapshot format is used, bounded to 2 MiB and
tagged with the delivered wasm's SHA-256. A changed build is refused before
restoration; ordinary game saves are kept.

A separate real engine field received touch focus and `Ada` through the browser
text bridge. After contraction to a 390 by 480 viewport, its painted caret
remained visible above the viewport bottom. This does not open or validate a
physical phone's keyboard, candidate list or browser bars. Those remain manual
checks on Android and iOS. The hidden input uses at least a 16 CSS-pixel font to
avoid focus zoom on browsers that zoom small text inputs.

The 100-degree camera ceiling was chosen by inspecting board, follow and
first-person native pictures. The starter's shallower portrait pose fits its
actual floor edges and star appearance points with a five-percent margin; the
board occupies about 82 percent of the width. Full widening is about 131 degrees
upright and makes the subject small. Native controls are byte-identical at
16:9, wider, and for an explicit fixed square. The actual primary-renderer
regression fails if its whole-window aspect is deliberately dropped. Explicit
secondary cameras keep their authored projection.

Reports and full-size PNGs are kept under the trial's private scratch folder.
No physical phone, Safari, memory-pressure eviction, screen lock duration or
mobile GPU performance was measured. Full verification remains pending CI.
