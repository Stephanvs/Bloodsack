# Design view, step four: a selection together

Shift-click adds a thing. Dragging from empty ground draws a frame in that
player's view and selects the things whose drawn bounds' centers are inside it.
The list supports the same Shift addition. Selected things have outlines, and
the panel keeps one primary thing for its component fields.

Move, Turn, Duplicate and Delete act on the whole selection as one Undo gesture.
Turn pivots around the average of the selected transform origins. A selected
parent carries its selected child once, including rotation around that center.
Typed Position is the group center, and F focuses the group. A mixed 2D/3D
transform selection refuses rather than partly moving it. Scale and component
code copying stay with one primary thing at a time.

Group drags freeze the initial poses and keep the existing preview, cancel and
Undo protocol. Numeric changes validate together on a copy before entering the
edit queue. Horizontal nudges retain each prop's terrain clearance. No game
step runs during these gestures.

Structural gestures use the existing level adapter on one trial world, then
encode one guarded arrangement. Duplicate keeps authored values and selects
the new group. A refused member leaves the entire queue and world unchanged.
Delete describes a fixed list of identities; choosing another thing before
confirmation cannot change what is deleted. Undo/Redo restores the group's
selection as well as its entity data. Linked members of one source placement
are duplicated or deleted once.

Selection, outlines, the frame and saved gesture selections live only in the
inspector. They enter neither saved shapes nor recorded edits. The ordinary
player receives the same component and arrangement formats as before.

Blood 0.0.30 was used with retained build data. The ordinary inspector package
passes 94 tests. Six focused selection/camera tests pass with group focus. The
generated level tests retain two different authored values through batch
Duplicate, Undo, Redo, Delete and replay; another case checks atomic refusal and
fixed Delete identities. The active-effects case deletes both playing owners,
keeps the game stopped and restores both on Undo. Existing drag regressions and
the three new selection tests pass together (18 tests).

| Check | Result |
|---|---|
| Ordinary inspector package | 94 passed |
| Selection and existing drag cases | 18 passed |
| Final group focus and camera cases | 6 passed |
| Final actual generated copy, group gestures and level/effect batches | 6 passed |
| Deliberate faults | All five caught |
| Real new-game inspector copy | Check, inspector suite and live-effect suite passed |

Five deliberate faults were caught: losing Shift addition, turning in place,
acting on only the primary member, changing Delete targets after description,
and ignoring the selection frame. Each source was restored in `finally`.

```sh
blood build sack_tool.main --dev -o .scratch/sack-multi.exe
# Supply the approved runner through BLOODSACK_CARD_RUNNER.
python tools/core/design_multi.py .scratch/sack-multi.exe --mutations
python tools/core/prove.py .scratch/sack-multi.exe inspector
```

The real-new-game inspector proof passes: its copied engine checks, its inspector
suite passes and its live-effect suite passes. The repository-only level test
template has the required marker and is absent from ordinary game copies.
No desktop input or speaker audio was used. GPU preparation used the supplied
runner. These are correctness results, with no timing claim. Full verification
remains pending CI.
