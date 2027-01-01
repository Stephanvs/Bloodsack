# The shared renderer in wasm

This experiment uses the unchanged Swarm game with `render.Renderer` and the
engine's clear and overlay passes. Production `engine/web` was unchanged during
the experiment. The final private build is based on `ef637d2`.

| Build step | wasm bytes |
|---|---:|
| Full renderer, every registry | 4,993,376 |
| Registry for render.Engine alone | 3,663,432 |
| Shared flat passes, without the 3D dispatch table | 2,751,443 |
| No native shader payloads on wasm | 2,527,191 |
| PNG decoder alone | 2,000,444 |
| Flat dimension policy, omitting 3D preparation | 1,833,589 |
| Blood `--opt z` | 1,306,438 |
| Blood `--opt s`, direct RGBA canvas | 1,463,339 |

The first five measurements preceded the rebase to `ef637d2`; the last three
use it. The dimension policy keeps the renderer and its plan, image arrivals,
flat layout and pass functions. It omits built-in models, perspective camera,
distant-light preparation and 3D uploads, and refuses 3D content by name.

The final registry has ten entries; Swarm creates only `flat_vs` and `flat_fs`.
No optional menu, lamp or lens layer is provided by this particular fixture.
Both loaded Swarm and the flat gallery match the Direct3D12 baseline exactly:
129,600 pixels each, maximum channel difference zero. All 180 recorded frames
end in the complete native state. Asynchronous packed readbacks, ordered
uploads and distinct uniform snapshots also pass. GPU caps say `waits: false`.
Normal drawing invokes no blocking readback or timer API. The renderer's
allocation retry calls `g.wait()`, which this backend treats as a no-op on a
device that cannot wait; snapshot and measurement APIs remain blocking tools.

Three fresh Edge profiles per path were measured under the card scheduler,
old host first and shared renderer second. HTTP caching was disabled. The
first frame was excluded from frame statistics, leaving 179 frames per sample.
The same real keyboard and mouse replay was used for every sample.

| Measurement | Old flat host | Shared renderer |
|---|---|---|
| First picture, ms | 1080.8 / 1042.7 / 917.2 | 760.4 / 915.4 / 788.1 |
| Mean CPU frame, ms | .373 / .335 / .268 | .317 / .343 / .329 |
| Mean completion latency, ms | 2.501 / 2.082 / 1.390 | 1.512 / 1.644 / 1.506 |

Completion latency runs from the synchronous frame call to the WebGPU queue's
completion callback. It includes browser scheduling and is not a GPU timestamp.
These are three samples on a shared workstation, not an idle-machine benchmark.
`--opt z` with an intermediate BGRA blit was smaller but regressed startup and
queued completion latency. Balanced size optimization and a supported RGBA
canvas avoid the extra blit and remove that observed regression.

The historical private fixture is preserved in the preceding experiment commit. The production
build now contains the same renderer path. `node tools/web/prove.mjs DELIVERY
NATIVE_STATE 3 --frame-times` repeats replay and measurement; reserve the shared
card first. The proof's `--pictures NATIVE_PNG_FOLDER` checks the native fixture
exports from `examples/web_picture_check`.

## Production migration

The production host now uses these same passes with a private static geometry
policy in `render.Renderer`. Native `open` and `draw` keep their signatures.
`sack build --web` selects `render.Flat2` for flat scene construction and uses
`--opt s`. The production Swarm delivery is 1,475,370 wasm bytes, with 11
reachable shader entries; raw startup transfer is 1,517,236 bytes. Its complete
180-frame state equals native. The production picture fixture still matches
both native pictures exactly, 129,600 pixels each, maximum difference zero.
These are functional checks; use the repeated reserved-card experiment above
for timing comparisons. Menus now use `screen.Screen` with the shared retained-state helper. Lamp
state migration follows separately.

The unchanged starter uses `screen.Screen` itself, not a second painter. Six
full states match native and all six 1280 by 720 pictures match exactly
(5,529,600 pixels, maximum channel difference zero). The delivery is 3,547,178
wasm bytes and 3,588,606 raw startup bytes, below its 4.55 MB guard. Two fresh
Edge profiles exercise keyboard and mouse separately; first pictures are
1,228 and 1,292 ms in these functional runs, not a reserved-card benchmark.
The shared typed keep/hold/drop helper reuses the actual screen atlas across
provide scopes and names stale handles. Desktop renderer bundles supply
lexical state, while the generated entry supplies retained handles.

## Rebased production check

After integration onto `93e47c1d`, all 541 native shader payloads and all audited
WGSL are unchanged apart from target-folded factory fields and stamps. Swarm
is 1,480,551 wasm bytes and 1,522,304 raw startup bytes. The starter is 3,552,961
wasm bytes and 3,594,160 raw startup bytes; all six states and pictures still
match native exactly.

A graphics-card reservation covers three fresh profiles of the old host, then
three of production, then the starter's keyboard and mouse profiles. Each
Swarm sample replays 180 frames; frame statistics exclude the first (179
samples). There is no HTTP cache. First pictures in milliseconds:

| Host | First | Second | Third | Median |
|---|---:|---:|---:|---:|
| Old flat | 1,354 | 1,056 | 1,034 | 1,056 |
| Shared renderer | 705 | 719 | 805 | 719 |

The median of the runs' mean synchronous CPU frame times is 0.269 ms old and
0.289 ms new, a 0.020 ms difference with overlapping ranges. Queue-completion
means vary substantially for the old host (38.69, 5.90, 3.85 ms); the shared
path has 1.35, 1.31, 1.47 ms. These include browser scheduling, not hardware
GPU timestamps. The starter's two first pictures are 820 and 859 ms. All runs
end in the complete native state without host or GPU problems.

## Retained 2D lamps in Edge

The joined base `fa93c7ce` plus the WGSL derivative hoists uses the production
build command for `examples/web_lamps_check`. This small game calls the existing
`two_rooms.bounce_room` scene with no browser-specific game source. Its native
reference and browser both draw all twenty frames, sending B at frame indices
4, 12 and 16 and D at index 8. Six checkpoints cover direct light, a later direct
frame, bounce, quarter-pixel camera movement, direct again and bounce again.

All six complete game states agree. All six 480 by 270 pictures agree exactly:
777,600 pixels, maximum channel difference zero. There are no host, GPU or
debugger errors before the intentional invalid PNG; that PNG returns zero and
names `broken.png`. Skipping `bounce_sources_cs` with `--omit-bounce` lets both
direct checkpoints pass, then fails the bounce picture with 70,520 pixels over
six levels and maximum channel difference 80. Each run uses its own fresh,
muted headless Edge process and profile, closed by the harness. These are
functional checks, with no startup timing claim.

The delivery has 24 reachable shader entries, 1,316,250 wasm bytes and 1,356,892
raw startup bytes. Per-response gzip level 6 gives 517,352 bytes; Brotli quality
6 gives 454,137. The static server must enable compression itself. All 70 native
render shader payloads are byte-for-byte unchanged from the joined base.

Dawn exposed two errors which native module validation could not find:
`flat_lit_fs` and `flat_mask_fs` used derivatives inside a branch on the flat
shape kind. The Slang sources hoist those derivatives only for WGSL. The browser
still receives asynchronous shader and pipeline validation errors after its
synchronous driver calls; those errors are logged, and preparation and recovery
remain separate host work.

## A late tile sheet

On joined base `4bd9a1fc`, `examples/web_tiles_check` adds a four-cell map to
the same room, using only `map.draw(mut cx.scene, cx.time.now)`. Its 16 by 16
atlas has two animation pictures, an asymmetric arrow and a standing tile.
The native driver loads that atlas after four fully drawn frames. The Edge
server removes it from the preload list and holds its real fetch for those
same four frames. It releases the bytes before frame five, without changing
game source or delivered files.

The twenty-frame replay has eight checkpoints. All eight complete states and
480 by 270 pictures agree exactly: 1,036,800 pixels, maximum channel difference
zero. The next frame includes the animation change. Separate native controls
remove animation, the mirrored arrow or the standing tile's casting; compared
with the final Edge frame they change 272, 248 and 7,110 pixels respectively.
The shadow therefore changes pixels beyond the tile's 30 by 30 box. Keeping
the atlas fetch pending with `--omit-late-sheet` must fail the arrival picture.
These are functional checks with fresh muted Edge profiles, not timing samples.

## The page and the native resize path

Milestone A, based on `59f2f971`, supplies point sizes and display density to
`FrameIn.resized` and `FrameIn.scale`; the renderer receives physical pixels.
The page has no fixed aspect ratio. The game's camera fit is the same one as
on the desktop. Window title, fullscreen and cursor requests use the same
game fields. Quit releases the host and focuses an accessible end page with
Play again; a missing WebGPU adapter gets one clear support page. A keyboard
player can use Shift+Escape for the page menu and return to the canvas.

The unchanged starter has fourteen full-state checkpoints in four fresh Edge
profiles. Thirteen pictures agree exactly with Direct3D12: 24,620,400 pixels,
maximum channel difference zero. They cover 390 by 844, 1280 by 720 and 2560
by 1440 windows, plus 390 by 844 points at density 3 (1170 by 2532 pixels).
The ordinary settings enter and leave actual browser fullscreen. Quit and
keyboard Play again work. The keyboard page menu pauses host frame delivery
and returns control, and the missing-WebGPU page exposes its heading and
button in the accessibility tree. Omitting resizing fails the first phone state.

A second ordinary game captures and releases its cursor, changes fullscreen,
resizes from 480 by 270 points at density 2 to 270 by 480 at density 3 and quits.
All nine actual browser input frames end in the identical complete native
state. Real relative MouseEvents deliver 30 by 10 points as 60 by 20 pixels.
Omitting capture fails the DOM pointer-lock check.

These are functional checks, not timing measurements. Headless Edge's default
permission rejects fullscreen even from a plain local button. Granting it in
the fresh disposable test profile permits the real DOM transition. A second
plain-button control establishes that its root accepts pointer lock only after
fullscreen, even when pointer-lock permission is granted; the actual game proof
uses that sequence. Windowed-browser capture is not established by this check.
