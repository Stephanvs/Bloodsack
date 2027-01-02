# Painting a room in the stopped game

Select a thing with a `worlds.TilePlan`, then choose Paint tiles in Build level.
The palette gives names, colour markers, legend signs and an eraser. Brush,
line, rectangle and fill edit cells; RMB picks and Shift-drag makes a straight
line. Each drag is one Undo step, even across many pointer frames. Escape,
lost focus, a hidden inspector or a resized view cancels an active gesture.
Go keeps accepted edits and ends painting.

Markers now prefer the tile's cropped atlas cell, then `Tile.color` or a colour
matched from that map's visible shape draws. Only a tile with neither keeps an
invented marker; the panel names that fallback. [Drawing follow-up and pixel
proof](tile-drawing-joins.md) records the corrected Hopper pictures.

The same bounded `cells1` input works without the inspector. A packet identifies
one entity, guards the previous plan's content revision and carries sorted
source-local cells with tile names. It has at most 4096 cells and no map or world
snapshot. Malformed, stale, duplicate, unknown-tile or oversized input leaves
both the plan and map unchanged. Automatic tiles use their ground name and fit
their neighbours again; individual pictures of an automatic ground stay out of
the palette.

## The source and what follows an edit

Save uses the existing Review changes and native compare-before-replace host
transaction. The copied level derive retains the actual TilePlan field path,
including a field named differently from `plan`. A writer matches old rows by
their world y coordinate. It replaces only changed string literals and inserts
new rows; unchanged comments, CRLF bytes, spacing, legend order and other kinds
stay. A newly used tile gets a free sign and an appended legend entry. Source
metadata exists only in the inspector copy, and does not change ordinary save
shapes.

Right and upward growth append cells or prepend rows. Downward growth appends
rows and lowers `TilePlan.bottom`, default 0, so old cells do not move. Painting
left of x=0 is refused by name: add another map or move this map explicitly.
One authored plan is bounded to 2048 rows or columns and 1048576 cells. Fill
stays inside existing row bounds, and refuses a region above the gesture limit.
Inherited prefab rows need explicit rows and legend on that instance before
saving; the shared prefab is never rewritten by this path.

Map drawing follows immediately. For gameplay collision the author writes,
before `phys2.step`:

```text
w.phys.stand_on_tiles(mut w.worlds.tile_map, w.transform, layer: 0)
```

The inspector copy generates the same call from concrete fields and invokes it
without an update or fixed step. Its adapter recognises a direct phys2.Part,
a worlds.Part or direct TileMap store, and a direct Transform2 store. Custom
store layouts need their own inspector bridge. Authored Chains retain their
authored collision. Custom lights, navigation and other data that game code
derives from tiles need Go; both the panel and guide say this. No Game hook was
added.

## Hopper witness

`python tools/core/design_tiles.py SACK` uses the real copied inspector, its
controls, guarded native file host, ordinary Hopper build and renderer. It opens
no window, sends no desktop input and plays no speaker audio. The retained
fixture reuses build data; every GPU call goes through the caller's card runner.

Starting from Hopper's existing level, the tool paints a second room through
five drags: a filled rectangle, its erased interior, an erased connecting door,
and two Shift-drag platforms. It changes no other kind. The final room spans
cells x=39 through 54 and y=0 through 11. The source grows from 40 to 55 columns.

| Work | Count |
|---|---:|
| Control activations | 12 |
| Paint drags | 5 |
| Navigation drags | 2 |
| Wheel gestures | 1 |
| Text edits | 0 |

Save/reopen, ordinary packet replay and inspector-to-ordinary snapshot restore
pass. Restore retains the host viewport, so the witness supplies the same host
size before comparing the full run. Both pictures have zero renderer problems.
The ordinary picture uses a camera that frames the new room; it changes no world
or recording, and does not claim that a player walked there.

- [Exact source diff](design-view-step-five-hopper.diff)
- [Method and result data](design-view-step-five-tiles.json)
- [Stopped palette and painted room](design-view-step-five-hopper-paint.png)
- [Ordinary replay's room](design-view-step-five-hopper-room.png)

Focused source cases verify exact unchanged bytes and reopening after new signs
and three-direction growth. The gesture witness covers brush, Shift-line,
rectangle, fill, Undo/Redo, eyedropper, Save review, bounded packets and Go/replay.
Its physics ray sees the newly raised roof while the game's tick stays fixed.
The ordinary package cases also check Unicode signs, atomic refusal, stale
guards, snapshots, fill limits and automatic grounds.

`design_tile_paint_mutations.py COPY` disables the stale-plan guard, suppresses
changed-row replacement and disables the drag's Undo entry, separately. All
three deliberate breaks fail their intended assertions. Only scratch-copy
sources are mutated, and each is restored byte for byte.

Package checks pass 509 sack, 130 worlds, 99 inspector and 189 tool tests; one
tool case is skipped because it requires Linux. The two copied source cases and
the stopped gesture/collision case pass too. The fresh-game inspector proof
checks a newly generated copy and its inspector and live-effect tests.

Full repository verification remains pending CI.
