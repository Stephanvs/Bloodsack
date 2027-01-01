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
exactly after cancellation. Each starter offers only its used left movement stick. A separate two-stick game
proves independent ownership, translated action buttons, rebinding and author opt-out.
Host control touches are consumed instead of also becoming pointer/UI touches.

This run used 390 by 844 and 844 by 390 CSS points, DPR 3, and Edge's native
`setSafeAreaInsetsOverride`. Insets were top 32/bottom 24 upright and
left 32/right 24/bottom 16 sideways. The canvas uses the entire safe area. During play the game shows its own Pause;
the page menu appears on title and paused pages. Games without pages get a round
menu sign inside the safe area. In landscape the 3D scene drew 1182 by 561 pixels
and the sharp UI/canvas 2364 by 1122. Automatic selects a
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
first-person native pictures. The starter's shallower portrait pose fits the
box containing its floor and star appearance points with a five-percent margin; the
board occupies about 76 percent of the width. Full widening is about 131 degrees
upright and makes the subject small. Native controls are byte-identical at
16:9, wider, and for an explicit fixed square. The actual primary-renderer
regression fails if its whole-window aspect is deliberately dropped. Explicit
secondary cameras keep their authored projection.

Reports and full-size PNGs are kept under the trial's private scratch folder.
No physical phone, Safari, memory-pressure eviction, screen lock duration or
mobile GPU performance was measured. Full verification remains pending CI.


## Checkpoint stalls and storage

The old path was measured in three fresh muted Edge profiles for each game and
CPU rate, nine checkpoints per profile (27 samples per cell). Rates are ordinary
and CDP 4x slowdown. Measurements used the shared graphics-card timing turn with
no other jobs from this trial. The one-MiB fixture holds 1,048,576 bytes of game
text; its actual snapshot was 1,053,828 bytes. CPU time includes the wasm writer,
JavaScript conversion and synchronous storage call. These are workstation and
emulation measurements, not phone timings.

| Game | Old CPU median, normal / 4x (ms) | Raw IndexedDB CPU median, normal / 4x (ms) |
|---|---:|---:|
| 2D starter | 0.7 / 4.1 | 0.3 / 1.7 |
| 3D starter | 0.6 / 6.0 | 0.3 / 1.5 |
| One-MiB world | 58.4 / 257.1 | 1.5 / 6.5 |

Old 4x ranges were 1.8-32.4, 2.8-20.3 and 176.4-455.8 ms respectively.
Raw 4x ranges were 1.2-19.4, 0.9-22.9 and 5.4-19.4 ms, including first-call
compilation. Raw storage completion medians, including asynchronous disk work,
were 2.2, 1.9 and 7.0 ms at 4x. Raw bytes also avoid decoding a binary snapshot
as UTF-8 before dispatching its message. Because even the repaired path can
exceed 3 ms, ordinary play has no periodic checkpoint. Hidden-page, pause and
explicit game-save events request one after the frame releases its session.

Runs and saved entries each have a 2 MiB allowance, in a distinct IndexedDB
database for each game name and address. The text bound counts UTF-16 storage;
run bytes stay binary. Former localStorage data is removed only after its game
has successfully migrated. Scene-detail preferences alone remain small localStorage
values. Browser origin-wide eviction and storage refusal are still possible.

The actual browser proof fills 2,400,000 localStorage characters, then writes
and reloads distinct two-MiB raw runs and different scores for two games at the
same address. Both retain their own bytes and scores; localStorage is unchanged.
An oversized write is refused before a transaction and preserves the prior run.
A served-source mutation that removes game identity fails this proof. A mutation
that restores periodic play-time saving fails the ordinary-play assertion.


## Delivery and frame cost

The final measurements used three fresh muted Edge profiles at each CPU rate,
390 by 844 CSS points, DPR 3, with the actual default-limit device and no
optional features. Twenty zero-time warmups preceded 30 measured gameplay
frames per profile: 90 samples per rate. There was no other job from this trial
during its shared-card timing turn. OS and driver caches remain shared, and no
quiet CPU interval was reserved. These are approximate workstation measurements.
Queue completion is observed from the CPU, not a GPU timestamp.

| Delivery | Raw / gzip / Brotli (MiB) | Wasm memory (MiB) | Retained requested GPU memory (MiB) | First complete picture, normal / 4x median (s) |
|---|---:|---:|---:|---:|
| 2D starter | 3.71 / 1.44 / 1.02 | 6.25 | 3.13 | 1.21 / 1.57 |
| 3D Automatic | 4.57 / 1.67 / 1.15 | 7.38 | 148.99 | 2.09 / 2.60 |
| 3D Full resolution | same delivery | 7.38 | 285.97 | 1.88 / 2.28 |

| Delivery | Frame CPU, normal / 4x median (ms) | CPU-observed queue wait, normal / 4x (ms) | Whole submitted frame, normal / 4x (ms) |
|---|---:|---:|---:|
| 2D starter | 1.00 / 2.30 | 3.00 / 0.90 | 3.90 / 3.95 |
| 3D Automatic | 1.40 / 8.00 | 4.05 / 4.00 | 5.50 / 12.10 |
| 3D Full resolution | 1.25 / 9.20 | 3.80 / 5.75 | 5.00 / 14.95 |

The 3D normal first-picture ranges were 2.087-2.115 s Automatic and
1.829-1.980 s Full resolution; at 4x, 2.428-2.621 and 2.202-2.791 s. Whole-frame
4x ranges were 8.3-18.0 and 9.7-22.8 ms. Overlapping ranges and driver cache
order do not support claiming an exact frame-rate gain from these samples.
Automatic keeps the 1170 by 2532 UI and uses a 585 by 1266 scene.

The three largest costs found were:

1. Full-resolution RGBA16Float targets: four of them alone request 90.41 MiB
   in Automatic. These include the temporal reconstruction/history path.
   Changing their encoding is an algorithm and image-quality change, not a safe
   small repair. They remain measured, rather than being hidden in the total.
2. The four-layer 2048-square sun-shadow map: 64 MiB. Balanced, Save power and
   small-screen Automatic now cap its side at 1024 while retaining all cascades,
   sampling matrices and texel sizes. This removes exactly 48 MiB: total tracked
   Automatic GPU allocation falls from 196.99 to 148.99 MiB. Full resolution
   restores the original size, and ordinary desktop defaults remain unchanged.
3. The wasm transfer: 3.59 MiB for 2D and 4.46 MiB for 3D, most of each delivery.
   The same complete 3D folder is 1.15 MiB with Brotli or 1.67 MiB with gzip.
   Serve compressed representations with their Content-Encoding and original
   JavaScript/wasm MIME types. No effect or model decoder was silently removed.

Other cheap removals release decoded CPU model copies after their vertices and
pixels reach the renderer, preserve the finished-path guard against refetching
failed models, and skip touch-layout work during keyboard-only play. The model
release regression fails when release is removed; actual animated-model/native
pictures and device recovery still pass. The checkpoint conversion improvement
and policy above remove the measured periodic stall.

The 2D measurement source is
`6314a141d83ee131e87ff9de33f047ddd0ed7980d6d118f6711bf59fe612b74d`;
the final 3D shadow comparison source is
`b7c21e194a5b074400306b5872f921d6259b6549a2f3024e8ee6f9f08a0892a4`.
The private cost reports also keep SHA-256 hashes of game.wasm, host.mjs and
wgpu.mjs. GPU inventory counts requested retained buffers, mips, arrays, depth
and sample counts; it excludes borrowed canvas surfaces, transient uploads,
driver padding and browser/compositor memory. Wasm memory is the committed
linear-memory size, not a process RAM measurement.

## A real-phone check

1. Build with `sack build --web`. Put the entire delivery folder, including its
   assets, on a static HTTPS host. Serve `.mjs` as `text/javascript` and `.wasm`
   as `application/wasm`, preferably with gzip or Brotli. A phone opening a
   workstation's plain HTTP LAN address does not get a secure WebGPU context.
2. Open that HTTPS URL in current Android Chrome or iPhone Safari with WebGPU
   support. Touch Play, move and catch stars, let a run end, then touch Again.
   Expect only the controls used by that game; the starters have one left stick.
3. Rotate while playing and show/hide the browser bars. Text should stay sharp,
   Pause should remain inside the safe area, and the canvas should use that
   whole area. Try scene-detail choices; Full resolution restores normal shadow
   detail. In the field fixture, type with the real keyboard and an input method;
   its caret and candidate list should remain visible. Emulation cannot certify
   that keyboard behaviour.
4. Switch apps or lock the screen, then return and touch Back to game. Sound
   should stop while away and start only after that gesture. Refresh the same
   build after a pause and expect continuation from its last checkpoint. Check
   the save status when storage is disabled or the build changed. Try Keep screen
   awake and verify a browser refusal is quiet.

No Android/iOS device, Safari, physical keyboard, thermal behaviour, battery use
or OS memory-pressure eviction was measured. A forced SwiftShader fallback
adapter (`vendor: google`, `architecture: swiftshader`, fallback true) passes the
2D flow without this machine's graphics card. The 3D software run reached its title
then timed out dispatching Play, so full 3D software execution is unproven. Full
repository verification remains pending CI; the real-phone checks above remain
manual.


## Final regressions and integration notes

After rebasing onto the repaired joined branch, package checks passed sack
461/461, pages 141/141, web 14/14, render 160/160, GUI 145/145, inspector 52/52
and sack-tool 152/152 (one Linux-only skip). The native platform suite passed
172/173 with an imposed offscreen driver; its one hidden presentation-surface
case then passed 1/1 with the Windows video driver it needs. Six Linux-only
platform cases were skipped. All three browser fixture games pass the deterministic quick gate, 3/3.
All 70 Node web tests pass. Full hardware Edge flows pass for both starters,
the keyboard field/storage fixture and the translated/rebound controls fixture.

The new fixture manifests `web_phone_check`, `web_touch_check`,
`web_checkpoint_check` and `web_framing_check` initially omitted `.Env`.
`platform.Computer` already required `std.sys.Env` at both the trial's original
20bf51df base and 8aaa8c72; it reads process arguments and settings. This was a
fixture omission, not a new update requirement. `sack new` already generates
`.Env` in the game's own capabilities. The four fixtures now declare it too.

The portrait replay regression fails when its fit_window writer line is
removed. Served-source controls fail when thumb ownership, canvas density,
page pause, checkpoint restore, ordinary-play checkpoint policy, game storage
identity or virtual-touch consumption is broken. The shadow-allocation and
CPU-model-release tests also fail when their protections are removed. After
model release the animated native-reference comparison passes at frames 12,
24 and 36, with 62, 34 and 77 of 1,316,640 pixels over 6/255, inside the existing
tolerance; device recovery preserves the live dump. Scientific comparisons
exclude browser menu chrome and explicitly keep their fixed camera projection.

The starter retains its original dark ground, `rgb(0.04, 0.05, 0.12)`. Only
the narrow-window branch changes the sky after `scene.day`, matching the light
returned by the sunlit ground. A small fill light in that branch lifts the
otherwise nearly black shaded board and objects. Wide desktop windows keep
the original sky and lighting. `Eye3.fit` takes two opposite box corners.


The required `python tools/core/prove.py SACK inspector in_3d` gate passes:
the inspector copy, inspector/live-effect tests, generated 3D game checking,
profiling, repeated pictures and the missing-system diagnostic all work.
`sack check --quick` on the field, touch-controls and checkpoint fixtures passes
all three deterministic games, with every system reached. The field fixture's
missing deterministic test was added when this gate correctly named it.


The earlier shadow-only SDL Direct3D12 camera control passes: 16:9, wider and
explicit fixed-square routing remains unchanged, and all seven saved native
camera PNGs are byte-identical across that addition. The later box-fit change
intentionally expands the starter framing bounds; its current measurements are
below. The actual
3D phone flow verifies Automatic uses 1024-square shadow arrays, Full resolution
restores 2048, and Automatic restores 1024 again without changing canvas density.


## Final sky and joined frame layers

The phone work rebased once onto
`31d61c1fb8943f6a064c0273d6ab058016ea6b5e67bd5f136b91616927fc159a`,
which unifies preparation and loading under `render.Passes`. Its new reflection
history also requires fresh native/browser comparisons. The earlier timing and
allocation tables above identify their original source commits; no new timing
claim is made for the changed reflection algorithm.

The rejected lavender delivery is retained as a rendered negative control. Its
actual score contrast is 2.77:1, correctly failing the required 4.5:1 assertion;
its sky/land bands differ by 59.24 levels out of 255. The first dark trial also
fails the band assertion at 14.42 levels. The final narrow sky uses side
`rgb(0.1054, 0.1151, 0.217)` and top `rgb(0.0985, 0.1078, 0.2053)`.
The calibrated portrait bands differ by less than 0.05 levels out of 255.
The board spans 886 of 1170 canvas pixels (75.7 percent). A central shaded
front-face pixel lifts from RGB 4/9/17 without the fill to 33/56/52 with it.
Landscape uses the unchanged wide-window lighting; its camera sees no horizon
in the measured background stripe.

The pixel gate measures the actual painted score location, erodes its white
glyph mask to exclude antialiased edges, and compares conservative ink and
local background luminance. Both starter flows require at least 4.5:1 in both
orientations. The 3D score measures 4.86:1 portrait and 4.94:1 landscape; the 2D
score measures 5.28:1 in each. Synthetic dark, lavender and unmeasurable controls
cover the measuring code. Horizon rows come from the submitted inverse
projection, outside the shader's blend, rather than an assumed camera pitch.

A fast round beside the native model comparison is now one command, using
already built deliveries:

```text
node tools/web/baseline-prove.mjs PATH_TO_3D_STARTER_DELIVERY .scratch/baseline
```

Its optional third argument replaces `build/web/web_solid_check`. It runs the
complete 3D starter touch/lifecycle flow and all five animated models at frames
12, 24 and 36, including device recovery, strictly at default limits with no
optional features. Reflections and their history stay enabled. It reports
execution separately from the native pixel comparison. Before the new reflection
repair this gate rejects the actual RGBA32Float/filterable history binding;
the failure is preserved as integration evidence.


The original and revised `draw_yard` functions were rendered through the same
joined engine at 1280 by 720, replay seed 1 at two seconds. Their complete PNG
bytes are identical (SHA-256
`333c699387b6716d2aa0ac2f584c5648d0c7055cb8c38d2b77b879be1bdbea57`).
This is the original dark-ground desktop appearance, rather than a comparison
against the rejected lavender version.

On the joined frame-layer base, affected suites pass: sack 461, pages 141,
web 14, render 161, GUI 145, inspector 52, platform 173 and tool 154. Platform
has six Linux-only skips and the tool one. Each of the field, touch-control and
checkpoint fixtures passes its deterministic test, and all 71 Node web tests
pass. The full-device 3D and baseline-device 2D touch/lifecycle flows pass.

All three `sack check --quick` fixtures pass after the rebase. Regenerated
baseline-device field/storage and translated/rebound action-control flows also
pass, including safe areas, input consumption, save isolation and actual text
entry.

The rebuilt silent native camera fixture passes its seven portrait captures
and asserts byte equality between authored and live-window routing at 16:9,
wider windows and an explicit fixed square.

The core `in_3d` gate passes on the rebuilt tool: a fresh generated game checks
with and without its empty asset folder, profiles, produces byte-identical
repeated pictures, and diagnoses the deliberately omitted system package.

The separate core `inspector` gate also passes: its generated copy checks,
inspector tests pass and live-effect editing tests pass. Both requested core
parts use fresh isolated projects and the rebuilt tool.
