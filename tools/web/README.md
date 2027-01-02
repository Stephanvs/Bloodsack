# Web target experiment

Build a static page with the installed pinned Blood compiler, clang and wasm-ld:

```
blood run sack_tool.main -- build examples/swarm --web
```

Serve `build/web/swarm` over HTTP or HTTPS. `sack build --web` generates its
export wrapper in a copied workspace; `examples/swarm/swarm.blood` is unchanged. The page handles the
frame loop and physical keyboard, mouse, touch and up to eight gamepads. Touch
drags on the left move, and on the right aim and fire. Saves use a key scoped
to the page and game. Web Audio starts on the first key or pointer press and
drops samples until then, so it cannot build a backlog before a gesture.
File requests use fetch inside `assets/` and arrive as later-frame input.

`baked.json` contains only the delivered `.baked` asset names, or `[]` for a
raw-only build. The host reads it before opening the game. World page files
stay out of this startup list. A missing listed bake can still use its raw file.
For a fresh unchanged 2D starter, `node tools/web/delivery-prove.mjs DELIVERY`
starts isolated, muted headless Edge, presses Play and moves the basket with
real keyboard input. Its report keeps every HTTP status and browser console
line and refuses missing files, game problems, GPU errors or script exceptions.

Existing `cx.haptics.rumble` output reaches the matching browser gamepad, or all
connected pads when no player is named. Dual actuators keep the two motors;
legacy pulse actuators get their larger value. Each request is capped at five
seconds. Zero duration stops an effect, as do page controls, hidden pages,
focus loss, unplugging a pad, graphics recovery and closing. A missing actuator
or a rejected request does not interrupt play. Physical hardware is unproven;
the tests below use only simulated actuators.

The canvas fills the available window, at the display's real pixels. Point size
and display density go through `FrameIn.resized` and `FrameIn.scale`, as on the
desktop. The game's own camera fit still chooses how much world it shows.
`cx.window.fullscreen`, `cursor` and `title` reach the page. A request that needs
a press can be retried from the page menu. Shift+Escape reaches that menu with
the keyboard; Back to game returns control. Quit ends on a calm Play again page.
A browser without WebGPU gets a readable support page with browser names and
the HTTPS requirement. The delivery uses plain HTML, CSS and modules, with no
framework or outside fonts.

The plain page menu also has Export save and Import save and restart. Export
downloads the game's existing saved keys and text values as a JSON file. Import
validates its format, game name and entries before replacing this game's save
and starting a new run. A refused file or storage write keeps the current game
and saved values, with the reason in an accessible status. The file limit is
2 MiB and 4,096 entries. Export covers what the game has saved, including any
saved run; it does not capture an unsaved live world. This needs no server API
or clipboard permission. Offline support remains separate.

Sound captions use `screen.CaptionBand`, shared with the desktop. Their default
temporary plate keeps the picture and pointer coordinates full-sized and paints
no dark rectangle while words are absent. Visible thumbs report their physical
clearance to the compositor; landscape action buttons use a row between the
sticks. The canvas already excludes CSS safe-area insets. Pages leave their
controls above the caption area. The saved reserved-band choice instead fits
the complete picture above captions and thumbs; `sack.CaptionPointer` maps
live input back into that picture. Presses outside it stay outside the game;
releases still reach it.
Short caption plates hug their longest visible line plus padding and remain
centred. Round touch labels measure the actual system font, shrink from 14 to
10 px if needed, then use initials; CSS keeps them on one line and the title
keeps the original full name.
The caption UI and atlas allocate only while captions are enabled. The build
selects its adapter automatically from the same layer table for menus, or from
wishes and speech in the game's packages. Plain games link no GUI or font data.

`examples/web_caption_check` supplies a silent four-colour picture, ordinary
pages, doubled text and both sticks with four action buttons. Build its browser
delivery normally. A `phone-prove.mjs` case with `"captions": true`, `width`,
`height` and `density` checks actual Painter uploads and saves title, plate,
quiet, reserved-band and pause screenshots. Use fresh cases at 1280x720/DPR 1,
390x844/DPR 3 and 844x390/DPR 3. Safe-area emulation is recorded explicitly.
`blood run web_caption_check.native.main` writes the corresponding shared
compositor pictures through Direct3D12 without a window or sound device.

The shared `sack.Reader` sends menu and game speech to a language-tagged
`aria-live="polite"` region. With screen reader mode keeps that region ready;
browsers expose no dependable screen-reader detection API. Never stops the
Reader. This path does not need `speechSynthesis` or an external voice service.
The browser and assistive technology control actual speech, interruption and
voice speed; no claim about a particular screen reader speaking is made by the
automated accessibility-tree check.

While a GUI field asks for `Window.typing`, a local textarea receives the
browser's input method, paste events and virtual keyboard. Its accessible name,
language and position follow the focused field. Composition is visible in the
same GUI field before it becomes committed text; commit and cancellation are
distinct. The textarea is hidden again when editing ends. It uses no clipboard
permission or background clipboard read. SDL editing events use the same
`InputEvent.Composition` stream, and `Ui.show` needs no game-specific bridge.

The build asks Blood which generated shader factories reach the browser's
renderer, and writes only those registry entries into its private copy. Swarm
uses 11 entries with the shared renderer; the last uncompressed startup was
1,522,304 bytes (1,480,551 bytes of wasm). `node tools/web/sizes.mjs FOLDER` repeats this calculation.

`render.Renderer` and its shared `render.Flat2` passes draw sprites, shapes, world
text and the HUD through `wgpu.Driver` and the engine's Slang/WGSL shaders. There is no separate browser
painter. PNG/JPEG/WebP images load before the first frame when listed in the
delivery, and later images load when first seen. Swarm's three PNGs are made
from its existing procedural sprites by `examples/swarm/assets/make.py`.
PNGs use Blood's decoder: a canvas round trip changes the RGB of transparent
texels and therefore the filtered edge of a sprite.
Built-in cues, file cues decoded by Web Audio, and game-mixed samples reach the
audio context after a press. Shared `light2.Lamps` now draws 2D direct lamps,
shadows and one diffuse bounce. Other effects remain experimental. A lost device
or late pipeline error rebuilds graphics while keeping the world. Physical gamepad
hardware is unproven; its mapping is tested with simulated browser devices.

`screen.show` menus use the same `screen.Screen` pass, font atlas and shaders.
The animation loop prepares new glyph fields for about three milliseconds per
frame, newest text first, without changing widths, input or saved state. A
temporary atlas shows ready ink while fields move into their original slots.
Once complete, the picture has the same slots and pixels as synchronous drawing.
Manual replay leaves this policy off; `sack_web_live_picture(id,1)` enables it
explicitly for a live proof. Saved pictures prepare every requested field.
Large menus use additional atlas pages instead of clearing earlier letters.
All live pages together are limited to sixteen; exhaustion is named rather than
overwriting the picture. A game still supplies fonts beyond the built-in coverage
as its own `.ttf` or `.otf` assets.

The generated entry retains its layer state across exported frame calls.
Menus and enabled captions put their shared painter in First preparation;
unused painters remain in Last. The inventory reads a lent menu without
consuming it. `python tools/web/layer_inventory_test.py` checks every family in
the browser layer table, including the generated glaze and caption bundles.
The build reads the UI field lent by the game's main, just as `sack shot` does.
To prove the unchanged `sack new` template, generate a project under this
worktree's `.scratch` folder. This example calls it `starter`. Prepare the native
driver and the normal web build, then trace incoming picture progress in its
private copied wasm workspace:

```
node tools/web/prepare-menu.mjs .scratch/starter
cd .scratch/starter
blood build menu_proof.main --dev -o menu-proof.exe
./menu-proof.exe
blood run sack_tool.main -- build --web
cd ../..
python tools/web/prepare-picture-input.py .scratch/starter
node tools/web/menu-prove.mjs .scratch/starter/build/web/starter .scratch/starter/menu-proof
```

The native driver uses Direct3D12 without a window or sound. It records both
Enter and mouse starts, pause and settings. Edge must reach the same complete
state at all six checkpoints, and its 1280x720 screenshots must agree with the
native pictures. `--omit-menu` deliberately drops screen draws in the test
server and must fail the title comparison. `--canvas-png` restores canvas
decoding and must fail on the star's transparent edge. Neither changes files.
The browser records the actual `noted`, `named`, `there` and `waits` that the host
hands to the game in each frame. The native driver replays that exact list as
`FrameIn.picture` before comparing raw state strings and pictures. Preparation
counts are recorded data rather than expected constants. `--omit-picture-progress`
removes that input only from native replay and must fail whole-state equality.
Tracing uses private message 1001, consumed before production typing and rumble
messages. The prepare script changes only the scratch copied wasm; the game,
normal engine source and production delivery path stay unchanged. Repeat it
after a normal build, which replaces that copied workspace.

`node tools/web/blocks-prove.mjs DELIVERY` validates light2's WGSL mask shader
in Edge and compares all 128 block bits of an 8192-pixel sparse mask with the
CPU definition, including patch boundaries and both 32-bit words. Its WGSL
workgroup gather avoids the unsupported plain-integer atomic translation;
native DXIL and SPIR-V bytes stay unchanged. `--omit-upper` deliberately loses
the second word of each patch and must fail. This is a shader proof, not a
claim about a complete game on its own.

The two-room game proves the complete shared lamp path with the normal build:

```
blood build web_lamps_check.reference.main --dev -o lamp-native.exe
./lamp-native.exe
blood run sack_tool.main -- build examples/web_lamps_check --web
node tools/web/lamps-prove.mjs build/web/web_lamps_check .scratch/lamp-native
```

The reference draws all twenty frames offscreen through Direct3D12. Edge receives
the same B/D keys through its debugger and checks six full states and 480x270
pictures: direct light, retained direct light, bounce, a quarter-pixel camera
move, direct light again and bounce again. It also checks a broken PNG diagnostic
names its path. `--omit-bounce` skips the bounce-source dispatch in the test server
without changing files and must fail the bounce picture. WGSL derivatives are
computed before the lit-sprite and shadow-mask kind branches because Dawn refuses
them inside divergent control flow; native shader payloads are unchanged.

`examples/web_tiles_check` uses `TileMap.draw` in that room. Build its
`web_tiles_check.reference.main`, run it, then use the ordinary web build and
`node tools/web/lamps-prove.mjs build/web/web_tiles_check .scratch/tile-native --tiles`.
The test server removes just `tiles.png` from the preload list, holds its actual
fetch through four drawn frames and releases it before frame five. Eight full
states and pictures include the arrival and the next animation frame. Native
control pictures remove animation, mirroring or the standing tile's shadow
separately; each must visibly differ, and the shadow must reach beyond the tile.
`--omit-late-sheet` keeps the fetch waiting and must fail the arrival picture.
The game source and the delivered files are unchanged by these controls.

For native comparisons of an unchanged starter at different window sizes:

```
node tools/web/prepare-page.mjs .scratch/starter
cd .scratch/starter
blood build page_proof.main --dev -o page-proof.exe
./page-proof.exe
blood run sack_tool.main -- build --web
cd ../..
python tools/web/prepare-picture-input.py .scratch/starter
node tools/web/page-prove.mjs .scratch/starter/build/web/starter .scratch/starter/page-proof
```

This checks title, play and pause at 390x844 and 2560x1440, the unchanged settings
and Quit at 1280x720, and a 390x844 window at density 3 (1170x2532 pixels).
Keyboard access to the page menu, Play again and the accessible missing-WebGPU
page are checked too. Its native replay consumes the same recorded picture
progress as the menu proof. `--omit-resize` must fail the first phone state,
and `--omit-picture-progress` must fail whole-state equality.

The recorded-input repeat on the joined browser host passed 228 menu frames
and 446 page frames, 20 raw state checkpoints and 19 complete pictures:
30,150,000 pixels, maximum difference zero. Both progress-omission controls
failed whole-state equality. Six separate lamp checkpoints also matched all
777,600 pixels. The presentation probe passed 1,800 guarded or ordinary game
frames across three profiles, with no Loading frame accepted in a timed sample.

`examples/web_window_check` uses only ordinary window fields. Build its native
`web_window_check.reference.main`, then its normal web delivery. Run
`node tools/web/window-prove.mjs DELIVERY NATIVE_EXE RECORD_JSON` to record real
fullscreen, pointer lock, release, travel, live resize and Quit, and replay every
input natively. Thirty by ten points of captured travel must become sixty by
twenty pixels at density 2. `--omit-capture` must fail the actual DOM lock check.
Headless Edge denies even a plain button's fullscreen by default, so these
disposable test profiles alone grant fullscreen permission. Its root document
accepts pointer lock only in fullscreen; the cursor proof uses that sequence
and a test-profile pointer-lock permission. Normal windowed-browser pointer
lock remains unproven here. No permission is changed in an existing profile.

## Graphics recovery and presentation

`node tools/web/recovery-prove.mjs DELIVERY` destroys the real device, waits for
the replacement, then injects an invalid graphics pipeline. It checks that the
last complete picture stays until recovery starts, and that both replacements
preserve the complete world and clock. The retained layers follow the same build
table on every device. `--menu` also requires the real Screen painter in the
unchanged starter. `--omit-validation` changes only the served test module and
must fail the held-picture comparison.

Window, Lamps and the unchanged starter passed nine exact picture comparisons:
3,542,400 pixels, maximum channel difference zero. The negative control changed
all 129,600 lamp pixels, maximum 255. Node host and driver tests passed 14/14;
the web and window fixture Blood tests passed 6/6. Full CI remains pending.

`node tools/web/presentation-times.mjs DELIVERY` measures 200 frames per mode,
in three fresh headless profiles at 1920x1080. The order is always-validate,
same-submit copy, then ordinary direct rendering. Each sample starts immediately
before `step` and ends when the next requested canvas-capture VideoFrame arrives.
It is a browser presentation proxy, not a physical display measurement. Card
access was reserved throughout each run.

| Mean step to captured picture, ms | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| Validate every frame | 20.30 | 20.51 | 21.03 |
| Ordinary same-submit copy | 3.86 | 4.88 | 4.67 |
| Ordinary direct canvas | 4.31 | 5.54 | 3.66 |

Each ordinary mode recorded zero guarded frames out of 200 in every run.
Timestamp queries on a separate device bracketed 64 alternating RGBA8 copies,
minus an empty-pass baseline, in five batches per profile. Per-copy batch means
ranged from 0.0225 to 0.6070 ms. Because some exceed 0.1 ms, ordinary frames use
the direct canvas path by default. Only a new resource, pipeline, size, recovery
or uncaptured error requires offscreen validation. The canvas copy in the
optional ordinary-copy path shares the draw's encoder and submit.

`firstPictureMs` includes a valid loading picture. `firstGamePictureMs` requires
the shared renderer to report a successful game draw and GPU completion; it is
kept separate so a loading clear cannot count as a completed game picture.

Functional manual replays use `pictureReady` from `edge.mjs` before comparing
game pixels. It waits for compilation that already started, then redraws the
same cached scene until the successful-game marker is present. It checks the
raw state dump and game-frame count before and after; neither may change.
`prove.mjs` reports loading and actual game completion separately. The Node
contract tests delay compilation and deliberately advance the game during a
redraw; the latter must be refused. A Loading marker cannot satisfy readiness.
These are functional manual timings, not production-loop startup or physical
display latency. Lamps, menus and page captures use the same readiness helper.
The presentation probe readies a real game picture before warmup, and rejects
Loading in every timed frame; it adds no readiness wait inside those timings.

## Captions and accessible reading proof

```
blood build web_access_check.reference.main --dev -o .scratch/access-native.exe
.scratch/access-native.exe
blood run sack_tool.main -- build examples/web_access_check --web
node tools/web/access-prove.mjs build/web/web_access_check .scratch/access-native
```

The normal game's source has no browser code. Forty frames include captions
off and on, Dutch and Greek, a muffled sound and a short cue, larger letters,
a press in the caption band and a press in the fitted menu. Eight checkpoints
compare complete native state and pictures; Reader decisions must equal the
live region's text, which must be exposed as a polite log in Edge's accessibility
tree. The proof also destroys the device while Greek captions are visible and
compares the recovered picture without another game update. Screen asks for
caption translations a picture ahead; recovery reuses the unchanged scene's
last translated words until its replacement state has them.

The final replay passed eight complete states and nine pictures including
recovery: 2,073,600 pixels, none over 6/255, maximum channel difference 1.
The caption-enabled fixture is 2,022,870 bytes of wasm and 2,081,757 startup
bytes raw, 816,347 with per-response gzip6, or 706,517 with Brotli6. Plain Swarm
is 1,532,086 bytes of wasm and 1,592,083 startup bytes raw. Its eleven shader
entries contain no Screen shader, and none of the three GUI font payloads is
linked; the caption fixture contains both Screen entries and all three fonts.

`--omit-captions` removes screen draws only after the off checkpoint and fails
the Dutch comparison: 106,706 pixels over 6/255, maximum 255.
`--omit-reading` disconnects the page callback and fails the game speech check
(`One bell`). Both alter only served test code. Physical screen-reader audio
remains unproven.

## Browser save-file proof

```
blood run sack_tool.main -- build examples/swarm --web
node --test tools/web/host.test.mjs tools/web/rumble.test.mjs tools/web/saves.test.mjs
node tools/web/saves-prove.mjs build/web/swarm
```

A fresh headless Edge profile exports with the keyboard, downloads a real file,
and selects that file through the page's actual file input. Unchanged Swarm
restarts with the imported best score of 123; import also removes an extra key.
The 241-byte, two-entry file preserves Unicode and the complete 64-bit identity
inside an opaque game value. Another game's file, malformed JSON and a simulated
storage-quota refusal keep the current run and stored save, with a focused
import button and an accessible status. The proof never opens owner files.
`--omit-export`, `--omit-storage` and `--omit-game-check` each fail an independent
assertion. Node also checks bounds, duplicate keys and atomic replacement.

## Browser rumble proof

```
blood run sack_tool.main -- build examples/web_rumble_check --web
node --test tools/web/host.test.mjs tools/web/rumble.test.mjs
node tools/web/rumble-prove.mjs build/web/web_rumble_check
```

The ordinary game's five requests produce six effects and five resets on two
simulated actuators in a fresh headless Edge profile. This checks both motors,
player-to-pad ownership, the five-second cap, explicit stop, disconnection,
page pause and close. No physical gamepad is used. Node also checks single
legacy actuators, rejected promises and a replaced effect's late completion.
`--omit-rumble`, `--swap-motors` and `--omit-stop` each fail an independent
assertion in the Edge proof. Native tests check the same fixture's resolved
pad requests; physical vibration remains unproven.

## Browser text proof

```
blood build web_text_check.reference.main --dev -o .scratch/text-native.exe
blood run sack_tool.main -- build examples/web_text_check --web
node tools/web/text-prove.mjs build/web/web_text_check .scratch/text-native.exe
```

The normal GUI game has no browser code. Two fresh Edge profiles exercise a
640x360 desktop and a 390x844 phone viewport at density 2. Real DOM composition
events come from `Input.imeSetComposition` and `Input.insertText`. Paste uses a
local event DataTransfer, and no test reads or writes the system clipboard.
The phone case opens the field by touch, has a real editable textarea with
`inputmode=text`, and exposes its Name label in the accessibility tree. Physical
phone keyboard appearance is unproven by emulation.

The native driver replays every actual event batch and compares raw state dump
strings, preserving complete integer identities. Four selected pictures per
profile cover preview, a one-frame Ctrl+A replacement, paste and ending the edit.
Before each manual frame the functional proof waits for compilation requests
that already started. This lets the next normal draw replace the loading frame;
it changes neither production presentation nor game time and measures no startup timing.
The replay passed 29 raw states and eight exact pictures: 6,188,160 pixels,
maximum difference zero. `--omit-composition`, `--omit-paste` and `--omit-focus`
change served test code and each must fail its independent semantic check.
Ctrl+A's native regression failed as `abcZ` instead of `Z` before the fix; a
separate regression keeps ordinary key rebinding unchanged.
The joined-startup repeat used 2,082,484 bytes of wasm and 2,151,660 bytes for
the five startup responses: 844,881 with per-response gzip level 6 or 730,192
with Brotli quality 6. This is the GUI fixture, including its bundled fonts.
The inspector's separate regression routes a composition to its open field
and otherwise to the game; forwarding that panel preview deliberately fails.

```
node --test tools/web/host.test.mjs tools/web/rumble.test.mjs tools/web/picture.test.mjs tools/web/picture-input.test.mjs
blood test engine/web
node tools/web/prove.mjs build/web/swarm native.txt 3
```

`prove.mjs` serves the delivery, starts a headless Microsoft Edge with a fresh
temporary profile and its own debugging port for every sample, and closes
only what it started. It never uses an existing browser. It captures the first
picture, checks a sprite pixel, injects real keyboard and mouse events for
the 180-frame recording, compares the complete state with the native fixture,
and checks touch delivery, a fetched file, a stored save and audio activation.
All test sound is muted. It writes `proof.png` and `proof.json` into the
delivery. Startup measurements require the shared card turn when workers
share a card; a functional proof alone is not a timing measurement. Set `EDGE`
to the absolute path of Microsoft Edge or Chrome when it is elsewhere.
`--gpu` also checks ordered uploads, distinct uniform snapshots and asynchronous
packed readbacks. For the matching native picture fixtures, build
`examples/web_picture_check` and pass `--pictures NATIVE_PNG_FOLDER`; the proof
compares the loaded Swarm and full flat gallery against `swarm-direct3d12.png`
and `flat-direct3d12.png`, allowing at most one pixel in a thousand over six
levels per channel. The initial result was exact agreement on both 480x270
pictures. Reusing the first uniform offset deliberately makes the GPU proof fail.

These measurements used Blood 0.0.27. The first fixture uses the unchanged `swarm.Swarm`,
records 180 frames with movement, aiming, firing and pause, serializes and parses
the recording, and prints its complete final state. It also steps one `phys2`
body 60 times. `headless.read_arguments` is reached in the same executable.

```
blood build web_check.main --dev -o probe
./probe > native.txt
blood build web_check.main --dev --target wasm32-wasip1 -o probe.wasm
node tools/web/parity.mjs probe.wasm native.txt
node tools/web/parity.mjs --self-test
```

The comparison rejects any changed byte, and its self-test deliberately changes
the physics result. This proves these reachable parts of `sack`, `phys2`,
`headless` and Swarm compile for wasm and that this recorded run agrees across
native x86-64 and wasm. It does not claim that every public function in those
packages works on the web, or that floating point agrees across every target.

A machine without wasm-ld can emit the IR and compile its objects there. Copy
the IR directory and objects to a machine with wasm-ld for the final link:

```
blood build web_check.main --dev --target wasm32-wasip1 --emit ir -o probe.ll
python tools/web/link_ir.py probe.ll objects --objects
python tools/web/link_ir.py probe.ll objects --link probe.wasm
```

`link_ir.py` uses the exact compiler flags from Blood's manifest. It installs
nothing. This split is useful when the machine that does compilation has clang
but no wasm linker.

To reproduce the fresh 3D starter comparison on Windows:

```
python tools/web/starter_3d.py .scratch/starter
node tools/web/starter-prove.mjs .scratch/starter/build/web/starter .scratch/starter/.scratch/native
node tools/web/starter-prove.mjs .scratch/starter/build/web/starter .scratch/starter/.scratch/native --budget-32
```

The creator uses `sack new --3d` and `sack add light`, selects Dynamic Low in
the game's ordinary desktop main, and checks that main before building either
reference. It captures the Direct3D 12 reference and builds the browser delivery
from the same game source. Its temporary reference package stays under scratch.
Choose a destination that does not exist yet.

The prover starts its own muted, headless Edge profile, steps twenty fixed frames
with the same menu and movement input, and compares six pictures and complete
raw state dump strings. Comparing the strings preserves negative zero and large
integers across the debugger transport. It writes `starter-proof.json` beside
the delivery. `--budget-32` instead checks a complete 3D picture and the named
split-pass choice when a device allows only 32 colour attachment bytes per
sample. The ordinary combined solid pass needs 36. A card that supports a
larger budget is requested automatically by the normal host.
Startup timings require the shared card turn, as with `prove.mjs` above.

`phone-prove.mjs CASES.json OUTPUT` validates complete pictures on an actual
default-limit device without optional features, using a fresh muted Edge
profile per case. Its JSON case objects have `name`, absolute `delivery`,
optional `front`, and `allowedProblems` words. The page switch is
`?test-device=baseline`, off in ordinary play. The proof asserts the actual
4/32/8 writable-texture/attachment-byte/storage-buffer limits and enabled
features, rejects runtime/GPU errors, saves nonempty PNGs and a JSON report.
The [phone results](../../docs/design/trials/phone-results.md) describe scope
and failure controls. Emulation does not prove a physical phone.

The baseline gate also runs ordinary/paged terrain with and without material layers,
and a family first lent during play in both arrival orders. Build
`examples/web_ground_modes` and `examples/web_ground_late` alongside the starter
and model fixtures. `baseline-prove.mjs STARTER OUTPUT [MODELS] [TERRAIN] [LATE_TERRAIN]`
defaults those terrain deliveries to `build/web/web_ground_modes` and
`build/web/web_ground_late`. The late proof holds real shadow pipeline promises,
requires existing ground to keep drawing, and admits the new colour and shadow
together. Both terrain proofs cover full and default-limit devices and write
PNG and JSON evidence. They make no startup timing claim.

For startup investigation, `startup-profile.mjs` observes three fresh Edge
profiles, each followed by a warm navigation in the same profile. The server
uses identity responses with a one-hour HTTP cache. It records wasm resources
and instantiation, adapter/device creation, shader sizes and duplicate bodies,
pipeline calls, compilation completion and the first completed surface submit.
It uses the existing manual first-frame path; confirm the picture separately.

```
node tools/web/startup-profile.mjs DELIVERY startup.json 3
node tools/web/pipeline-profile.mjs capture DELIVERY requests.json
node tools/web/pipeline-profile.mjs isolated requests.json isolated.json
node tools/web/pipeline-profile.mjs concurrent requests.json concurrent.json
```

Pipeline capture replaces compilation with descriptor recording and suppresses
submission. It is an inventory probe, not a rendering proof. `isolated` then
compiles each captured request in a fresh profile; `concurrent` starts them all
together in one fresh profile. Both use the async WebGPU methods and wait for
actual pipeline completion, without drawing. Split large request lists into
separate files for short card turns. Keep their optional `index` fields when
repeating a subset. Timing commands need the card scheduler. The
[startup report](../../docs/design/webgpu-startup.md) records the first results
and the cache and sampling limits.

`node tools/web/startup-live.mjs DELIVERY REPORT.json 3` measures the ordinary
player loop instead of the manual first frame. It records loading, the first
successful submitted game picture, actual Dynamic draws and separate compositor
cadence through one second after full light. A warm visit immediately follows
closing that page, so unfinished optional compilation is included in that reload
case. Basic-to-full gaps are reported only when a separate basic picture existed.

The startup observer also accepts up to six pairs and an optional close delay:
`node tools/web/startup-live.mjs DELIVERY REPORT.json 6 mixed` alternates closure
immediately after detected full light and one second later. Each report retains
the actual close delay, raw compositor timestamps and the wide-window gaps.
Basic-to-full gaps start at the first observed basic game compositor frame;
loading gaps remain in the wider trace. Before a shared-workstation measurement,
stop competing CPU jobs and record a five-second total CPU baseline as well as
reserving the card.

`node tools/web/async-recovery-prove.mjs 3D_DELIVERY REPORT.json` is the combined
async/recovery regression: lose a real device with pipeline tickets pending,
redraw the unchanged cached scene to full light, guard its first async use, then
exercise Dynamic's still-world path after its 120-frame boundary, then require zero guarded of 200 ordinary redraws. Raw state text must stay identical.

The live startup observer follows guarded offscreen draws through their later
canvas-copy submit. Its game and full-light timestamps end at canvas-submit GPU
completion; the earlier offscreen submissions remain in the trace and are
excluded from those headline times. It asserts this boundary for the first game
picture in each visit.

`node tools/web/shaders-prove.mjs REPORT.json [KEY_PREFIX] [REQUESTS.json]` checks
all matching generated WGSL entries in actual Edge at the game host's enabled
limits. Compute entries also get a real implicit-layout pipeline. The complete
run adds 17 exact card, paint and liquid factory states; an optional captured
request file adds its full states too. The report retains compiler/module/
pipeline refusals and explicitly marks the known native-only VFX and virtual-
geometry paths. Any new unclassified refusal fails the run. This submits no
GPU commands and makes no timing or image claim. The committed summary is
[the complete Edge audit](../../docs/design/webgpu-edge-audit.json).

For default full-light parity after progressive startup, use an owned scratch
copy of a fresh 3D starter inside this checkout's `.scratch` directory:

```
python tools/web/progressive_fixture.py .scratch/STARTER
node tools/web/progressive-prove.mjs .scratch/STARTER
node tools/web/progressive-prove.mjs .scratch/STARTER --replay --omit-full
node tools/web/progressive-prove.mjs .scratch/STARTER --replay --omit-picture-progress
```

The last two commands must fail. The creator refreshes the scratch engine from
this checkout, instruments only its private web copy, and builds the native
reference and browser delivery. The game source stays unchanged; the scratch
delivery becomes a test fixture and must not be used for startup timing.
`--native-only` rebuilds its reference without repeating the browser build.

The browser records actual incoming picture progress and raw input. The native
reference replays those inputs and the same accepted pipeline inventory for
every attempted frame, including waits. Both keep default quality and jitter.
The prover enters Play through the real menu, requires unpaused simulation,
clears the title for 20 game frames, and compares six complete visible full-light
pictures plus raw state strings. A full-light render plan behind an opaque menu
cannot pass as this proof. Private trace messages use 60013/60014 and are consumed
before the production host; typing and rumble messages 13/14 pass through.
The [recorded result](../../docs/design/webgpu-progressive.json) keeps the limits
and negative-control evidence.

To repeat the large-glyph proof with a font asset of your own:

```
blood run sack_tool.main -- new .scratch/glyph_check
python tools/web/glyph_fixture.py .scratch/glyph_check PATH_TO_CJK_FONT.otf
```

In that disposable project, build its normal web delivery with
`blood run sack_tool.main -- build --web --out build/web`, and build
`glyph_reference.main` as a native executable. Then run
`node tools/web/glyph-prove.mjs DELIVERY NATIVE_EXE FONT.otf OUTPUT` from the
engine checkout. `--force-exact` is a deliberate failure control: it must fail
the gradual-preparation guard. `blood run --release glyph_cost.main -- FONT.otf`
measures exact Latin and Han field cost without a card. See
[`glyph-results.md`](../../docs/design/glyph-results.md) for the method, exact
picture results and the remaining growth-copy hitch. The fixture takes an asset;
it fetches no font and installs nothing. `menu-prove.mjs --live-glyphs` uses
preparation-only redraws and requires zero native pixel differences for ordinary
starter menus.

`python tools/web/prepare-menu-cost.py SACK_NEW_2D_PROJECT --live` adds a CPU
probe without changing the game. Build `menu_cost.main --release` in that
project, then run its executable from the project's folder. It times stable
title and settings pages, separately for `screen.show` lending and for a whole
paused frame plus lending. Each part has one discarded warm batch and five
measured batches of 4,000 frames. It opens no graphics or audio device. Build
without `--live` against a pre-live engine for the baseline. Pin only these
measurement processes to the same core and alternate their order; include
normal game frames instead of interpreting a lending-only number as a full
frame. See the controlled samples linked in the glyph results note.

Small CJK font and shaping proof: prepare a disposable starter with
`glyph_fixture.py PROJECT FONT.otf --words UTF8_TEXT_FILE`. For the supplied
six-character kana/Hangul test text, run `glyph-prove.mjs` with `--small-text`.
It types decomposed kana and Hangul into the actual browser field, requires
all original bytes in native state, and compares every pixel. This explicit
small-fixture mode makes no glyph scheduling-budget claim and cannot combine
with `--force-exact`; the default 3,000-glyph proof keeps its budget guard.
The test-only licensed font and subset recipe are described in
[`engine/gui/fonts/README.md`](../../engine/gui/fonts/README.md).

`text-prove.mjs DELIVERY NATIVE_EXE OUTPUT` exercises the unchanged
`web_text_check.Game` in a private headless Edge profile at desktop and phone
densities. It compares raw native states, exact screenshots and candidate
rectangles against the painted caret. It checks selected clauses,
selection-only changes, cancel, commit, event paste and editable focus.
`--omit-range` and `--omit-caret` are failure controls for clause forwarding
and candidate placement. The proof uses local event paste, never the owner's
clipboard. Phone emulation does not prove a physical keyboard or OS candidate list.


`phone-prove.mjs CASES.json OUTPUT` is the shared phone trial runner. A case with
`"phone": true` runs touch-only starter play, orientation and safe-area changes,
suspension, device destruction, reload continuation and the ending. Add
`"spatial": true` for its 3D scene-size assertion. A `"phone": true, "field": true`
case for `web_phone_check` proves real field focus/text and keyboard-sized
viewport contraction. Cases still support the restricted-device picture and
animated-model comparisons described above. All use fresh muted headless Edge.

The phone flow uses painted widget centres returned only when the inspector
asks. It dispatches actual CDP touches rather than invoking game button
callbacks. `--break-thumbs`, `--break-density`, `--break-page-pause` and
`--break-checkpoint` corrupt only served JavaScript and must fail their matching
flow checks. `--break-motion`, `--omit-model-files` and `--broken-model` remain
the material/model controls. The report names every served fault. The safe-area
command is discovered from Edge's protocol; an explicit CSS environment-value
fallback is labelled when native emulation is unavailable. Frozen/active pages
use focus/active emulation before touch resumes.

## Running picture costs

`frame-fixtures.py examples` reproduces the eight `frame_cost_*` packages from the existing starter, mirror room, terrain, sea and pond. Four default-tier lamps are the starter's only addition in its lamp variant. The pond omits its separately registered demonstration glass pane. The generator copies no engine and starts nothing. Each package has its normal browser main and an offscreen `frame_NAME.native.main` entry.

Build the native entry with the pinned compiler and the browser main with ordinary `sack build --web`. `frame-cost.mjs DELIVERY OUTPUT WIDTH HEIGHT` opens fresh muted Edge and runs the normal animation loop. It waits for the complete picture and a stable pipeline cache, warms 60 frames, records 60 frames of page work without GPU-query instrumentation, then records 60 frames with asynchronous GPU timestamps. CDP TaskDuration includes page-thread tasks; synchronous `Host.step` durations and frame-start intervals are kept separately. No GPU wait or mapping blocks the measured frame. The timing device requests only the additional timestamp-query feature when supported, including on the otherwise baseline device. Native D3D12 has no timestamps in SDL: its separately labelled render proxy repeats a recorded draw sixteen times between completion waits.

Use `--play` for starter/lamp play, `--rays` to require actual ray changeover, `--baseline` for baseline rendering limits and `--require PREFIX[,PREFIX]` to require actual submitted feature programs. `--both` measures 720p then 1080p in one fresh profile for fixtures without an author end page. Starters use one short interval per fresh profile so their authored end page never replaces play. All result files retain per-frame samples, the saved world, actual program entries, device requests and payload hashes.

Run every timing command through the workstation's `card.py`; alternate browser and native turns and repeat each row in several separately released turns. `frame-turn.py PREFIX -- COMMAND` records total CPU load and the native CPU window marked by the fixture. The browser result records CPU load over its measured CPU window too. `frame-pair.py PREFIX EXE` runs the two native dimensions in one turn. These tools change no delivery and make no phone-performance claim.
