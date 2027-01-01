# Stopped placement, step one

Implemented against joined base `3cf814d229ba95cda9574dd6f39ed8add19f9f95d4d19fa5b6ea7c89d4ecd38e`,
with Blood 0.0.30. This is the first step of [the approved design](../design-view.md).

Run `sack run --inspect`, Stop, choose a thing, and drag. Move supports 2D and
3D, world or local axes, and projected planes. Turn supports 2D. Shift snaps;
arrows nudge. A drag is one undo entry. Escape, focus loss, hiding the panel,
and a changed viewport cancel the active drag. Clicking a handle without
dragging still selects or cycles things behind it, within that player view.

The preview changes a cloned world and carries its children without advancing
a game hook or tick. Go or Step puts the accepted component fields into the
existing recorded-input batch and ends the placement undo list. The panel says
how many changes Go keeps. Both physics packages already treat an authored
transform change as a teleport; the inspector uses that same path.

Copy Blood produces an exact one-line `sack.Transform2`, `sack.Transform3`,
`sack.Offset2`, or `sack.Offset3` value. Copy level uses the level's degree and
Y-X-Z rotation convention. It is offered only for an unambiguous unattached
root, with an explicit transform and valid scale. It is a pose snippet: preserve
the placement's other fields. Nested instances, defaults, and uncertain kinds
retain component copying with an explanation. No placement command writes a
source or level file.

## Ordinary game size

One native `--dev` 3D starter baseline was built, then one after the initial
implementation and one after its interaction fixes. Each after fixture replaced
only the copied inspector sources, retaining the same game, other engine
sources, compiler, flags, and build data. PE section sizes were read from the
output files. This is a size check, not a timing measurement.

The baseline source was `0dbde4a40a701dab70998f1055688d5e21b7e02cde4527bcffb91b2b84870178`;
the initial implementation measured was
`c36c861be1ce4b7d9b75d27d2cdfcdd82e2063c5facdd3e23d00cdf36f910e00`,
and the final interaction fixes measured were
`421e75c94c3ed318e07e02a20d3cefd15138c4904111933a9f43926bf382b133`.
Both after builds give the sizes below.

| Bytes | Before | After | Change |
|---|---:|---:|---:|
| Executable | 16,022,016 | 16,022,016 | 0 |
| `.text`, virtual | 11,212,500 | 11,212,500 | 0 |
| `.text`, raw | 11,212,800 | 11,212,800 | 0 |

All on-disk PE section sizes match. The final executable's resource section has
eight fewer virtual bytes, with the same on-disk size; its code is unchanged in
size. The inspector remains in the generated tool copy; ordinary game data and
the shared component-edit codec did not change.

## Checks and pictures

- The final inspector package passes 72 cases, with zero failures or refusals:
  33 executed and 39 reused from the test cache.
- The 18 placement geometry, copy, and session cases cover fixed screen length across
  zoom, distance and density; wider hit areas; projected axes and planes; local
  snapping; cancellation; input ownership; gesture undo; child offsets; exact
  replay; the last drag sample arriving in the same frame as Go; cycling across
  a split-view boundary; and leaving a text field by clicking the canvas.
- `examples/design_check` passed two integration cases: both physics body types
  stay put during preview, teleport on resume and stay moved on later steps,
  and copied level poses parse and reload. Resumed runs replay exactly.
- Six isolated intentional breaks each failed the expected assertion, with no
  compiler refusals: fixed screen length, wider catches, cancellation, click
  forwarding, parent offsets, and accepted recorded edits. The two added
  interaction regressions also failed on the implementation before their fixes.
- The requested whole-workspace `blood check` passed. The generated inspector
  proof checks and tests the measuring copy, including live-effect editing.
  Full verification remains pending CI.

`python tools/core/design_view.py SACK` makes the requested native 1600 by 900
captures. It uses real Hopper source and its level, the guide's yard program,
and two stacked player views of that yard. Each picture drives a real inspector
session, stops it, selects an entity, makes three nudges, and hovers a handle.
The normal Direct3D 12 renderer and inspector UI draw the result without a game
window or audio. Stacked views leave both handles visible beside the panel.
The output includes `hopper.png`, `yard.png`, and `two-players.png`.

## Limits for the next step

3D Turn is deferred with design approval. The existing recorded-edit codec
refuses quaternion text and nested `rotation.x` fields. An inspector-only
quaternion codec would leave an ordinary replay unable to apply the recording.
The panel explains the limit; Move and Copy preserve the current rotation.

Source identity, guarded file Save/Reload, supported Scale, Add/Delete, and
adoption remain separate steps. No shared codec, ordinary game state, compiler
pin, or source-file editing was added for this step.
