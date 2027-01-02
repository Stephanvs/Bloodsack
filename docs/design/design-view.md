# A design view while the game runs

All three approved steps are implemented. Step three's evidence is ready for review.

## What the author does

Run `sack run --inspect`, press Stop, and click a lamp. The panel shows
`harbour.level / west.bulb`, its parent, and Move, Turn and Scale. Drag arrows,
arcs or scale handles, with numbers and an optional grid: in the picture plane
for 2D, on chosen axes/planes for 3D, through the clicked player's view. Escape
cancels; one drag is one Undo. Physics, effects and game time stay stopped.

Build level offers the level's kinds, their comments, a search and required values; click to
place one, or hold Shift to repeat. Duplicate or Ctrl+D keeps authored values. Delete shows which children go too; Undo restores them. Save level previews the changed
lines and writes the original project asset. Restart keeps the arrangement;
Go continues the stopped run with the accepted edits.

File-based games need no new main call, registration or layer: keep
`@derive(sack.World, worlds.Levels)`, their `worlds.Part`, spawn queues, and
`worlds.open_file(mut w, mut cx, LEVEL)` in update. The tool supplies an adapter
in its inspector copy. Other games get temporary handles. Inline levels need
export to a `.level` asset and a changed load; Blood literals are not rewritten.

## What exists, and what is missing

[Picking](../../engine/inspect/pick.blood),
[ownership](../../engine/inspect/whose.blood), stopped playback and recorded
field edits exist. The handles preview a cloned world while field edits wait
for the next game step. `worlds.Levels` supplies kinds, defaults and validation; `Level.text` keeps
comments but standardizes formatting. Preview respects existing edit refusals;
an anchored effect stays put and says why.

Step two supplies source identity in the generated inspector copy: `Placed`
holds a name and unfolded index, while the adapter retains original text,
revision, syntax-node identity and instance path when loading. Entity numbers and line numbers alone
are insufficient. `worlds.capture` exports current values and flattens parents;
the adapter instead patches explicitly edited values and preserves untouched
text and comments. It never saves incidental simulation state.

Convert child edits to local offsets; keep groups and prefab instances, writing
instance overrides. Root deletion includes its subtree; dangling links refuse
the transaction. Never silently change a shared prefab. Ambiguous mappings stay
temporary.

Scale is uniform `Transform3.scale`, or `Sprite.scale` labelled Picture scale:
`Transform2` has no scale. Colliders keep their size. Unsupported custom drawing
keeps the numeric inspector.

## Runtime things, undo and disk changes

A code-made thing says **Made by code, in no level file. Copy the line into your code.** Move it for this run,
or explicitly choose Place in level, a file and declared kind. Adopt the current writable values
of that kind. Warn that its code spawn still runs and may duplicate
it at restart; removing that spawn is a code edit. Do not guess its kind.

Undo/Redo changes the draft and preview, including children and links, never
disk. Undo after Save makes it dirty again. Go/Step applies the accepted batch
as recorded input and ends this authoring undo session. Back rewinds gameplay,
never a disk save; dirty drafts require Save or Discard before Back/Restart.
Historical source versions stay temporary until restarted against the current
file. Structural commands use guarded version-one `arrange 1` input that carries
entity identities, components, links and the level stage, leaving unrelated resources live.

Save validates, checks the exact bytes last read, then atomically replaces the
file through the host. Changed/missing files refuse Save and retain the draft:
offer Reload or Save copy, without automatic merging. Reload starts new history.
Changes during play are offered for Restart, never loaded automatically; own
saves cause no reload loop. `--watch` currently watches sprite shaders only.
Automatic detection of external level changes remains outside this step. Writes
stay outside hooks; replay uses the recorded file arrivals and checks their original bytes.

## Three independently useful steps

1. **Move a stopped thing.** Translation handles in 2D/3D, coordinates, preview,
   Cancel and Undo/Redo; resume through recorded field edits. Prove no tick
   advances during dragging, replay agrees, and parents/split views work.
2. **Keep an existing placement.** Add source identity, Turn and supported Scale,
   local offsets and instance overrides, and guarded Save/Reload for file levels.
   Prove save/reopen equality, focused diffs, untouched comments and siblings,
   Undo after Save, and preservation on external edits/failed writes.
3. **Build the arrangement.** Add kinds, required-value forms, placement,
   deletion and adoption. Prove Undo restores subtrees/links, invalid placements
   change nothing, create/delete replay exactly, and restart reproduces the layout.

Leave out terrain/tile painting, prefab-definition editing or deleting a
prefab's internal child, reparenting, arbitrary code rewriting, collision
resizing, custom-draw adapters, sleeping streamed regions, multi-selection,
collaboration and undo across resumed sessions. No separate editor executable
and no authoring UI or source identities in an ordinary game build. Shared
recording support and its measured code-size change are reported in the evidence.

Step-two evidence: [source saving, 3D poses and ordinary replay](research/design-view-step-two.md).
Step-three evidence: [building Hopper with the tool, ownership and replay](research/design-view-step-three.md).

Evidence: [loading/capture](../../engine/worlds/load.blood),
[text/hierarchy tests](../../examples/worlds_check/level_tests.blood),
[Hopper's file load](../../examples/hopper/hopper.blood), and
[newcomer placement/origin mistakes](trials/newcomer-3d.md). Checked
`examples/levels_check` too: it exercises model levels of detail; text-level
witnesses are in `examples/worlds_check` and `engine/worlds/text_tests.blood`.
