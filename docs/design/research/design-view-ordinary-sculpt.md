# Sculpting ordinary ground

Bind the authored asset when creating the ground:

```blood
let land = worlds.Terrain.new(64, 0.5, edits: "yard.edits")
// Set up the base's heights and materials here, before the first frame.
```

Keep the normal `ground.show` loan and `phys.stand_on` before `phys3.step`.
The derived world requests the asset through ordinary recorded file replies
and holds fixed steps until it is ready. Missing files start from the base so
the first Save can create one. Other read errors and changed bases refuse.
Without the binding, Shape ground shows the constructor line to add.

Stop, choose Shape ground and arm the brush. Gold follows the outside of its
surface footprint; blue marks the full-strength centre. Size is a radius in
world metres. Raise and Lower use metres per second; the other tools use a
blend per second. Flatten keeps the height at the start of the drag. Smooth
uses the four adjacent authored samples. Material blends the first four
materials with eight-bit weights. Pointer jumps sweep the intervening ground.
One drag is one Undo, including held-pointer application between input events.
Lost focus, resize, hiding the panel or Escape cancels the active gesture.

The stopped preview lends its own ground to drawing and refreshes the normal
`phys3.stand_on` cache without a fixed tick. The generated inspector composes
that refresh with an author's existing inspection hook. Other game-derived
data, such as navigation or custom lights, follows the game's normal rebuild
path after Go.

## Save and gameplay changes

Review edits shows the text difference before Save. The host checks the exact
original bytes under a file lock before atomic replacement. A first Save
exclusively reserves a missing `.edits` name. Existing files, changed bytes,
unwritable files and paths outside assets refuse while retaining the draft.
Reload and restart reads the source into a fresh history. Source text and file
identity stay out of saved worlds; a restored snapshot needs Reload before Save.

Play's changes never become authored values. Each authored ground keeps the
geometry and paint marks of its accepted base plus edits. A brush touching a
32-cell chunk changed during play, including its smoothing and mark halo,
refuses by chunk coordinate. An unrelated chunk can still be sculpted and
saved. Go keeps craters and holes and adds accepted sculpting elsewhere.
Restart loads the authored ground alone; gameplay makes its changes again.
This conservative chunk policy can refuse unchanged samples near a crater.

## Format and bounds

```text
# A retained comment
ground-edits 1 BASE_FINGERPRINT 64 0.5
height 8 12:1.25 13:1.5
paint 9 12:0,255,0,0
```

Coordinates belong to the untransformed local grid. Heights use shortest
round-trip f32 decimals, without quantising the base. Paint uses four bytes
whose total is at most 255; zero falls back to material rules. Columns and newly
appended rows are sorted; existing rows keep their place. Duplicate rows or columns, malformed values and non-finite heights
refuse before applying anything. Comments and unchanged row bytes survive Save.
Returning a sample to its original base value removes its record.

The header fingerprints the size, spacing, material rules and cached geometry
and paint marks. It guards the base's content, not a particular code expression.
Changing only the entity transform keeps local edits valid. There is no implicit
rebase: restore the old base or explicitly select a new edits filename.

Ordinary ground supports up to 8192 cells per side. One gesture has at most
65,536 changed samples and 65,536 brush moves, with an 8 MiB final packet.
One authored overlay has at most 1,048,576 changed samples and a 16 MiB file.
Recorded edits contain guarded final samples, not pointer motion, and ordinary
games replay them without an authoring host. The held preview applies deltas
in place; Undo and replay use the coalesced final packet and its revision count.

## Reproduce the proof

```sh
python tools/core/design_sculpt.py PATH_TO_SACK
python tools/core/design_sculpt.py PATH_TO_SACK --bench
```

The isolated retained fixture starts with `sack new --3d`. Its original stars,
basket, pages, sky and camera remain. It adds flat bound ground, a house and a
physics ball. All height and material changes use inspector controls. The
proof checks six drags across five brush modes, one Undo and Redo for the hill,
stopped collision without ticking, a real native Create, ordinary reopening,
and the ball's movement. It writes the reviewed diff, authored asset, pictures,
recording, snapshot and rolling trace. A separate ordinary build replays and
restores the inspector output.

The benchmark measures complete stopped inspector CPU frames, including hit
testing, sample application, controls and preview drawing commands. It excludes
GPU submission and upload. It records the first application separately, then
12 warm moves for Raise followed by Material, radius 2 m and spacing 0.5 m, at
8192 cells. First modification can copy the shared height buffer; first paint
allocates the mixed-material buffer. The output CSV retains every duration
and file size. Full repository verification remains pending CI.

## Delivery A results, 2 January 2027

The starter yard's six tool drags changed 118 heights and 30 material cells in
a **2,274-byte** file. The hill reaches about 1.96 m; the house's site is flat
within 1 mm at the checked samples. The native ball moved from
`(3.9, 3.194, -1)` to `(8.978, -0.054, 0.573)` over 180 steps, with nonzero
spin after contact. It rolls down the hill and eventually passes the yard edge.

The browser loaded the same edits file, matched the native terrain digest and
ran 100 fixed steps without game problems. Its ball reached
`(4.673, 1.776, -0.722)` with nonzero spin. Its narrower viewport invokes the
starter's existing camera-fit rule, so its framing differs from the native
offscreen picture.

| Complete stopped CPU frame at 8192 cells | Raise | Material |
|---|---:|---:|
| Warm moves | 12 | 12 |
| Median | 0.849 ms | 0.817 ms |
| Range | 0.803 to 0.885 ms | 0.722 to 1.000 ms |
| First application, one observation | 232.240 ms | 117.487 ms |

The benchmark overlay is **1,826 bytes**. These measurements include the
inspector, hit test, final-sample validation, coalescing, text draft, controls
and two-ring drawing commands. They exclude GPU submission, uploads and ground
rendering. First height changes can copy the shared whole-height buffer; first
paint allocates the whole mixed-material buffer. Warm timings do not promise
that the first interaction is equally quick.

The changed packages passed 951 tests: sack 511, worlds 139, inspect 102 and
sack_tool 199, with one Linux-only tool case skipped. Subsequent focused checks
passed both inspector cases, including scaled-ground strength and visible
ring drawing. Five authored-terrain cases pass. Four deliberate faults were
caught by executed assertions: changed base, runtime crater, missing Undo and
external source conflict. Real native Create, existing-file refusal and exact
byte comparison pass. The ordinary build replays the inspector recording
exactly and restores its snapshot's world, tick and frame.

[Raw timings](ordinary-sculpt/largest.csv), [rolling trace](ordinary-sculpt/rolling.csv),
[saved edits](ordinary-sculpt/yard.edits), [reviewed difference](ordinary-sculpt/edits.diff)
and [machine-readable results and source fingerprints](ordinary-sculpt/result.json).

Stopped preview, including the visible gold and blue surface rings:

![Stopped tool-authored yard](ordinary-sculpt/stopped.png)

Ordinary desktop loading the saved asset:

![Ordinary desktop yard](ordinary-sculpt/desktop.png)

Ordinary browser after 100 fixed steps:

![Ordinary browser yard](ordinary-sculpt/browser.png)

Paged ground, immutable page roots, checkpoints and saved gameplay storage are
outside this delivery.
