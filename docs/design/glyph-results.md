# Large live glyph sets

The shared GPU painter prepares new distance fields for about three milliseconds
per live frame, newest text first. Measurement, field caret positions and game
state stay synchronous. Tests, exact replay and saved pictures finish every
field. There is no game option or worker thread to configure.

This change fixes a reproducible atlas fault. The previous 1024-wide atlas grew
from 256 to 4096 rows, then cleared itself in the middle of a picture. Sequential
Han letters reached that reset at glyph 1,886. The first letters lost their ink,
and a later picture regenerated them. Pages now keep earlier letters intact.
Only idle pages may be reclaimed, before a later picture. Sixteen pages are the
limit; exhaustion is named rather than overwriting a picture.

The host keeps first-request order while generating newest text first. Ready
fields use temporary pages until their canonical turn. Promotion copies field
bytes and preserves their original metrics. Temporary buffers are released when
empty. Completed queue entries are discarded. No clock or cache enters a hook,
recording, snapshot, text measurement or caret calculation.

## Exact pictures and state

`tools/web/glyph_fixture.py` prepares a disposable `sack new` game with 3,000 Han
scalars and a Name input. It takes a caller-supplied font asset. Browser and native
use the same game source. The proof uses the official Noto Sans Mono CJK JP
Regular 2.004 OpenType release (16,424,156 bytes), supplied privately. No CJK font
is embedded in the engine or this proof tool.

`tools/web/glyph-prove.mjs` starts headless Edge with a fresh temporary profile
and private debugging port, disables physical gamepads and clipboard access,
mutes audio and closes its processes. It records actual input and file delivery
frames, then replays them natively. It inspects only its own GUI upload stream.
A completed picture needs all 3,006 ink quads and zero temporary quads.

Final measured run: 1,617 raw frame states match native byte for byte. The
960 by 800 final WebGPU picture matches native Direct3D12 in every RGBA byte:
768,000 pixels, zero differing pixels, maximum channel difference zero. Enter
opens the Name input and inserting AVATAR reaches the saved world value.

An earlier version packed fields in completion order. Its final image differed
at 41 pixels, including two by more than six levels. Exact-mode Edge differed
at zero pixels. Preserving canonical slots removes that difference without
relaxing the comparison.

The ordinary starter menu proof also enables live glyph preparation and finishes
its ink using redraws that do not advance the game. Six title, play, pause and
settings captures, each 1280 by 720, match native with zero differing pixels and
zero maximum channel difference. Actual keyboard and mouse input reaches the
same pages. Raw native states match. Every redraw preserves the raw game state.

## Field generator cost

Only the speck-removal interpolation changed: reuse five horizontal RGBA pairs
for each cell, and stop after finding a wrong sample. Field dimensions, outline
distances, final pixels and character metrics stay the same.

`tools/glyph_cost` makes fields without a graphics card. Each process runs one
warm pass, then five measured passes of 95 printable Latin scalars and 256 Han
scalars. Before and after binaries ran on the same core, in BAAB/ABBA order:
20 measured samples per version and script. Median times were 31.0085 to
23.1559 ms for Latin (25.3% less), and 221.0320 to 179.3205 ms for Han (18.9%
less). Exact hashes over every RGBA texel match: Latin 12710096486843809021,
Han 9066316095920695043. These controlled numbers supersede noisier unpinned
exploration. The baseline is the field implementation at
`31321a2c19656c3894f391d3b530431b3d785199f7373f7dbab52d3f09fec478`. Its
field source blob is `b10c0c2324575f634429361d8b413fa6666c7f2cba087196aa4eba4826a4a37e`;
the measured optimized blob is `669f525c8aa208482036f8518639aea05b74b1fb7615d3c6372dd46507227d16`.
[All controlled samples](research/glyph-cost.json) are retained.
`glyphs_tests.blood` keeps the baseline Latin golden.

## Browser limits and growth copies

The initial live replay had a 110.2 ms cold frame during play, at 921 ready
letters. A diagnostic repeat located it at growth to 1024 by 4096: 17,825,792
texture upload bytes, 111.3 ms CPU time, about 0.1 ms in texture creation itself.
This was a copying and upload hitch, not font arrival or an indivisible field.

Bulk row copies, uploading only rows that contain fields and leaving unchanged
pages alone reduced the same growth to 8,474,624 bytes and 50.7 ms. Replacing
WebGPU's per-byte snapshot append by a standard bulk append reduced that growth
sample to 45.8 ms; the second 4096-row growth was 30.4 ms. That standalone change
is commit 689bf049bcfe758bb23498a4354c00e15014c2c9e6eb4a68b276417bc864883f.
Each growth number is one observed frame, not a controlled performance estimate.
A second texture filled in advance is left for later; the remaining synchronous
growth copy can still hitch during play.

The final replay has 1,568 cold CPU frame samples: median 6.2 ms, p95 8.2 ms,
maximum 45.8 ms. These include the game and synchronous upload work. Font
parse/arrival and asynchronous GPU waits are excluded. The before-bulk replay
has median 7.4 ms and p95 9.8 ms. Exact-mode's font-arrival control took 6,817.7 ms
while making every field; live arrival samples were 45.3 to 67.8 ms. Font parsing
itself is still synchronous. The full official font is deliberately much larger
than a game subset.

Uncompressed download for this full-font fixture is 18,644,310 bytes. Its first
complete game picture was observed at 1,130.1 ms. The two ordinary starter runs
downloaded 3,807,350 bytes each and reached a complete picture at 1,111.8 and
1,100.0 ms. These are isolated headless observations, not network or device
benchmarks. A static server may apply compression.

## Regression controls

Focused tests cover atlas overflow and idle-page reuse; reverse preparation with
identical canonical slots and pixels; vanished-prefix progress; newest text;
font replacement and fallback addition; synchronous saved pictures; and unchanged
recorded state and field caret. GPU simulation covers page batching, texture
coordinates, used-row uploads, resource recovery and the first missing-character
box invalidating an already copied empty atlas.

Deliberate private mutations fail as intended: restoring atlas overwrite,
changing one field byte, packing by completion order and truncating upload
snapshots, uploading the entire unused texture capacity and a zero-identity
atlas stamp update. `glyph-prove --force-exact` fails the gradual-preparation guard while
still preserving its exact picture. The private control files are restored.

Validation on the joined base: GUI 127 tests, core 458, screen and shot 102
combined, desktop host 167 (six Linux-only cases skipped), browser host 10,
WebGPU 10 and relevant Node tests 11 pass. The final focused glyph and recording
selection has 11 passes, including the added stamp case. Fresh ordinary 2D and
3D starters both pass `blood check`; the recording derive explicitly excludes
the presentation policy. The CPU measurement entry checks, and generated API
documentation is current. Full repository verification belongs to CI and remains
pending. The following sections describe kana/Hangul composition, the small
licensed CJK test subset and IME clause/candidate support. The final section describes the font-loading recipe.

## Steady menu cost

The first atlas implementation made stable live menus more expensive, despite
having no fields left to generate. `Glyphs.ask` still scanned maps and
`resolve` cloned and rebuilt every letter. A controlled same-core comparison
of the unchanged 2D starter measured title lending at 0.1265 to 3.7180 us/frame
and a whole paused title frame at 10.1305 to 17.3136 us. Settings lending was
0.3242 to 8.3404 us, and its whole frame 24.7179 to 35.9788 us.

The baseline source is 3a1bbdf41b6e125de6ee890fe5a456c20e70111fc7832d5bb4f2d6fa8264c8ff;
the first atlas source is 4228be41fda95226cb3c209e15460ab4a664cf3555391be678cdd4cf64638941.
Eight native processes ran in BAAB/ABBA order on the same core. Each discarded
one warm batch and measured five 4,000-frame batches per page and part: twenty
samples per version, page and part. The GPU simulator supplied no real device;
the outer clock measured CPU time. [All samples](research/menu-cost-initial.json)
are retained. `prepare-menu-cost.py` and `menu-cost.blood.in` prepare the probe.

The shortcut retains fully resolved letter places and their range mapping.
Equal requests skip map lookup and sorting; font changes, new fields,
promotion and page eviction invalidate it. It still takes the current boxes,
images and clips. An empty reclaimed page no longer reallocates each frame at
the page cap. Focused tests cover these cases and fail under deliberate
mutations. GUI 130 and both painter packages' 102 tests pass.

Follow-up quiet window for the shortcut: same core and alternating method,
20 samples per version, page and part. Title lending measured 0.1355 to
2.1645 us/frame, whole paused title frame 11.8675 to 18.8826 us. Settings
lending measured 0.3374 to 4.3243 us, whole settings frame 26.9621 to
36.6124 us. The residual is about 2.03/3.99 us in lending and 7.02/9.65 us in
the whole frame. The shortcut reduces lending work; it does not erase the
whole-frame overhead. Baseline frequency differed between windows, so no
controlled percentage reduction across those windows is claimed.
[All follow-up samples](research/menu-cost-fast.json) are retained. The fast
binary used the tested settled-cache source, now joined on main c6c7392a.

## Small font, kana and Hangul

The test-only renamed Sack CJK Test subset decodes to 10,564 bytes, with
69 scalars and 70 glyphs. It comes from the official Noto Sans Mono CJK JP
Regular 2.004 release. The reproducible recipe pins the original file hash,
keeps only the engine's used layout features and refuses a subset over
16 KiB. Full OFL and copyright notices accompany the encoded fixture and
are in THIRD_PARTY.md. Copied games exclude the `_tests.blood` font data.

Glyph selection composes adjacent kana voice marks and modern Hangul
components when a font has the resulting glyph. Paragraphs keep their raw
UTF-8 text, byte ranges, line-break input and editing boundaries. Extra marks
still belong to the same grapheme. Seven focused tests cover actual CID CFF
ink, equal NFC/NFD glyphs and metrics, caret positions, all 11,172 modern
Hangul syllable numbers, missing coverage, raw-byte editing and complete
menu quads/atlas pixels. Disabling composition makes both the real-font
kana and Hangul tests fail, and the private copy is restored.

An isolated Edge proof loads this small font over fetch and types NFD kana
and conjoining Jamo into the actual Name field. All 54 raw frame states match
native, including the original typed bytes. Six static display characters
plus three typed display characters reach the GPU as exactly nine ink quads.
All 768,000 final pixels match Direct3D12 byte for byte, maximum difference
zero. Download was observed at 2,227,895 bytes and first picture at 1,410.4 ms;
this small shaping fixture makes no scheduling-budget claim. The browser
uses its own headless temporary profile, muted with pads/clipboard stubbed,
and closes afterward. Strict Japanese locale tailoring and dictionary line
breaking remain outside this text layout support, as stated in the guide.

The completed package run passes all 137 GUI tests and 102 screen/shot tests.
Fresh ordinary 2D and 3D starters both pass `blood check` on the joined base.
Full repository verification remains pending in CI.


## Selected IME clauses and candidates

Composition range events use Unicode scalar offsets, separate from preview
text. Existing text-only recordings still parse and place their caret at the
preview end; new `compose_range` lines retain the selected clause. Browser
UTF-16 selections are read after the DOM input value changes, including
selection-only updates. SDL forwards its scalar start and length. GUI ranges
expand to whole graphemes, and a preview visually replaces the committed
selection. Cancel preserves that selection and its bytes; only typed text
commits. A clause underline and highlight do not mutate the field's value.

The painted caret is carried as presentation-only `Widget.caret` metadata,
without entering snapshots. Native SDL converts drawable pixels to window
points for `SDL_SetTextInputArea`. The browser positions its real editable
textarea with the caret's rectangle, mapping canvas pixels through CSS scale;
both hosts include the caption fit. No OS candidate list is simulated.

The actual isolated Edge proof replays the unchanged `web_text_check.Game`
source at 640x360 density 1 and 390x844 density 2. All 18 desktop and 19 phone
raw states match native. Six captures at each size include selected clauses,
selection-only range changes, committed replacement, paste and ending the edit.
All 9,282,240 pixels match exactly, maximum difference zero. Ten editable DOM
candidate rectangles match their native painted carets within 0.1 pixel.
[The proof counts and limits](research/ime-proof.json) are retained.
Phone emulation proves editable focus and placement, not a physical phone
keyboard. The browser uses its own private headless profile, muted audio and
local event paste; it never accesses the owner's clipboard and closes itself.
This functional replay does not claim a startup timing measurement.

Focused input/GUI cases pass, including old and new recording round trips,
clamped scalar offsets, supplementary scalars and combining/Jamo boundaries.
The SDL device tests call the actual hidden-window candidate-area setter and
getter, and inject editing offsets without touching desktop input. Node's
12 host cases include surrogate-pair conversion and CSS/parent-offset mapping.
Three deliberate private GUI defects fail: appending the preview to selected
text, suppressing the clause highlight and omitting painted caret metadata.
Two browser controls fail by assertion when clause forwarding is omitted or
the candidate anchor is moved. These private controls restore their sources.


The GUI/core package run covered 600 cases. Its only failure was the exhaustive
recording test's old event count after adding `CompositionRange`; the count
was corrected and all 12 recording cases then passed. This covers 140 GUI
and 460 core cases. The desktop host passes 171 tests with six Linux-only
skips; screen/shot passes 102 and the browser host 11. Generated API docs
are current. Full repository verification remains pending in CI.
The inspector's exhaustive input match also forwards clause events to the
owner of an open field. Its 51 tests pass; dropping that route fails the
ownership test. Both fresh ordinary 2D and 3D starter checks pass after the
inspector match was updated.


## Loading font assets and finding the recipe

`ui.load_font(mut cx.files, FONT)` is safe to call in every update, including
paused pages. It reads a `.ttf` or `.otf` through the normal recorded file
path and adds a fallback, or replaces an explicitly chosen face. Its source
checksum, index and font epoch live with the actual decoded font assets.
Unchanged files return before parsing or field generation; their host checksum
is already cached. `Fonts.round` is not part of the recipe.

Readiness is not a saved game flag. A live UI retains its assets when a
snapshot is loaded over it. A fresh UI after restoration decodes the restored
file once. A missing file or malformed font names its path through the existing
file problems; built-in letters remain available for the menu. A malformed
font uses `Files.refuse`, so a corrected file can be retried. The five focused
cases cover repeated frames, both restoration paths, missing and malformed
files, corrections, revised assets and direct face replacement. The GUI package
passes 145 tests. Four private mutations demonstrate that these cases catch
repeated decoding, readiness without actual fresh-UI assets, missing malformed
file diagnostics and a stale face epoch.

The guide shows a licensed asset path, the loading call, fallback versus face
replacement, file errors, pause behavior, packing and the font notice. Both
2D and 3D `sack new` source and project instructions link to that section.
The small licensed-font proof fixture also uses this helper; its saved `loaded`
value is only an observation recalculated every frame.

The desktop caches the final window-point candidate rectangle and field ID.
A stationary open field does not call `SDL_SetTextInputArea` again. Movement,
scale conversion, a different field or reopening text input requests a new
area. A 50-request regression case asks once, then checks each invalidation;
forcing repeated updates fails its private control. The desktop host package
passes 172 tests with six Linux-only cases skipped. Full verification remains
pending in CI.


On joined base 521cbc681535a18fa87eaefaccdf84c9f6081ebdb46686b1822dfefc41336256,
the recipe fixture's unchanged game source runs natively and in wasm. The
isolated Edge fetch proof matches all 46 raw states, including the original
24 typed UTF-8 bytes, and all 768,000 final pixels, maximum difference zero.
Its six static and three typed display characters are nine ink quads. It
observed 2,244,587 downloaded bytes and a first picture at 1,166.7 ms. This
is one isolated startup observation, not a benchmark or improvement claim.
[The retained proof](research/font-recipe-proof.json) records the limits.
The code measured is dfd9b5da19bfe4063949c61ffcc1f3cab0cc0d197cc2f353fb473a3d0e1819ab;
the final evidence addition changes no engine or game source.

Both newly generated ordinary 2D and 3D projects pass `blood check` on that
base before adapting the disposable 2D fixture. Their project instructions
and source link to the recipe, include the helper and exclude the encoded
test font. All 141 sack-tool package tests pass with one Linux-only skip.
The API generator reports zero further changes. The proof closes its own
browser and processes. Full repository verification remains pending in CI.
