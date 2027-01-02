# Solid tile joins and palette pictures

Hopper's dark joins predate tile painting. The flat renderer at the pre-paint
base `b5d1ff46685284864bed83f545b8ef3ac6ee5a78e8ee5475f157797b75150825`
and joined painting base
`14a7723c998ddadfcbfffb800573de1069b68f12825bbbee4b096fe56e70b454`
has the same Git blob:
`7122308c5642d85eab735e1d1b274f1cc6ea5126f004d53560009c494621f068`.
The box geometry also stayed unchanged. Independent antialiased rectangle edges
blend two partial covers at a shared pixel, so the background shows through.
This affects row joins as well as chunk boundaries.

`map.draw_boxes(mut scene)` marks only full solid square cells for sharp raster
edges. Their colour defaults to `Tile.color`, or white; the optional `color`
tints it. Layer opacity, casting, order, offset and parallax are respected.
`place` and `scale` transform the map. Different colours or casting rules stay
separate. Shaped solids still need their own drawing. Geometry methods `boxes`
and `chunk_boxes` remain for physics, lights and diagnostic use.

Hopper now uses one call, `map.draw_boxes(mut scene, 0, outside: 30.0)`, and its
rock declares its own grey. The helper chooses chunks from all scene cameras
and emits only boxes that meet them. The default `outside: 0.0` needs no whole
map bounds scan; an explicit outside extension computes the bounds, as Hopper's
old loop did. The audit found no other ordinary box-drawing loops in games,
the guide or generated templates. The coloured box-decomposition diagnostic
keeps the geometry method on purpose.

Axis-aligned solid map edges are sharp even when a map moves or its camera
scrolls slowly, as atlas tiles already are. Turned maps and shadow coverage
retain the smooth path used by picture edges. Ordinary `Scene.shape` rectangles
keep their existing partial-pixel coverage and motion.

## Native pixel witness

Build `blood build tile_picture.main --dev -o OUT`, then run `OUT DIR fixed`.
It opens no window or audio device. Use the caller's GPU runner when one is
required. The tool writes pictures and `result.json`.

A 64 by 64 map crosses four chunks. For rectangles and an atlas with a
contrasting neighbouring cell, the witness checks every pixel whose centre is
more than one world unit from the outer rim against a deep rock sample. That
sample must also differ from the background. Cameras and zooms are:

| Camera x, y | Zoom | Pixels per mode | Old rectangle mismatches | Fixed |
|---|---:|---:|---:|---:|
| 32.17, 31.83 | 2.75 | 29,241 | 341 | 0 |
| 31.71, 32.29 | 5.35 | 65,536 | 511 | 0 |
| 32.37, 32.13 | 11.30 | 65,536 | 511 | 0 |

Atlas mismatches are zero before and after: 160,313 pixels per mode.
The atlas pixels are uploaded explicitly; a background-only picture is refused.
Each pair uses the last of eight offscreen Direct3D12 snapshots, in rectangle
then atlas order, so renderer preparation is complete before comparison.
The witness then moves an ordinary rectangle 0.1 pixel on each of ten frames.
Every frame differs from its predecessor, and all 2,621,440 bytes match the old
renderer reference exactly. These are correctness checks, not timings.

For the reference, only `engine/render/flat.blood` was temporarily replaced
with the joined base's bytes while building the reference executable, then
restored byte for byte in `finally`, with no other compilation running. Run
the reference as `OUT DIR baseline` to require visible seams and save ordinary
frames. Pass that DIR as the third argument to the fixed program to compare
the ordinary frames. Restoring analytic tile edges fails the seam assertion;
deliberately sharpening every rectangle fails the distinct-frame assertion.

## Palette and game witness

An atlas marker uses the tile's normalized source crop with white tint. With no
atlas, `Tile.color` supplies a known colour; the inspector can also match an
owned shape at a nearby authored cell. Only an unknown tile uses the old
invented marker, and the panel says so. Automatic grounds use a representative
picture. The GUI reuses image-item storage for the crop.

The final Hopper proof repeats the real stopped controls, native source Save,
reopen, ordinary replay and snapshot restore. Its marker must equal the rock's
`[0.24, 0.27, 0.36, 1.0]`. The action counts remain 12 control activations,
5 painting drags, 2 navigation drags, 1 wheel gesture and no text edits.
No desktop input or speaker audio is used.

Camera culling exposed another stopped-view defect: navigation used to change
the camera after drawing, so a distant room could be omitted before the viewer
looked at it. Stopped redraw now supplies the viewer's cameras on a context copy
before drawing; split views retain their own cameras. Navigation changes redraw
culled content, while unchanged stopped views reuse it. A regression pans to an
initially omitted object, compares exact live snapshots, and checks Go restores
the game cameras. Restoring the post-draw-only behavior fails that visibility
assertion. Both Hopper picture paths require distant marked room draws. The
ordinary witness likewise frames its draw-only context before drawing.

- [Exact samples, ordinary-frame hashes and game results](tile-drawing-joins.json)
- [Old rectangle joins](tile-drawing-joins-before.png) and [marked tile joins](tile-drawing-joins-after.png)
- [Stopped palette and room](tile-drawing-joins-paint.png)
- [Ordinary replay's room](tile-drawing-joins-room.png)

Whole changed-package tests pass: 509 sack, 194 render, 134 worlds, 146 GUI,
101 inspector and 17 Hopper cases. The final generated Hopper and fresh-game
inspector proofs pass, including the copied inspector and live-effect cases.
Root `blood check` and `python docs/api.py --check` pass. No shader changed, so
shader stamps are unchanged.

The saved shape of a tile set or map changes because `Tile.color` was added;
level source that omits it keeps its default. Full verification remains pending
CI. The native pictures do not establish browser raster equality.
