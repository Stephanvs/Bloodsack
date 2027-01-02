# Four shorter forms for game code

This implements four proposals from [the boat-game review](newcomer-boat-shorter-forms.md), starting from joined `6ba6e9f5` with Blood 0.0.30. Terrain allocation, planar steering and first-pair queries remain proposals.

## Effects prepare their picture

Declare `fx.Part.for_picture()` or `fx.Stage.for_picture()`, keep `fx.step3` or `Stage.step` explicit, and lend the stage to Scenery. `for_picture` names the purpose; `on_card` would name an implementation detail. Processor stages remain the default.

A resource marked `@sack.World(presents: true)` implements `sack.Presents`. The world's generated `picture` hook prepares it after late_update and before read-only drawing. Resources that do not opt in generate no call. A handwritten world forwards `World.picture` to any world it wraps. No new field is added to a stage's saved shape.

Preparation retains the last loan when there are no new orders. Explicit legacy `hand_over` keeps its old behaviour. The inspector prepares its independent preview even when the game stage has no pending orders, without consuming game seeds or changing saved state. A missing Scenery layer is named in renderer problems, and the layer's existing missing-loan refusal names the presentation line.

Physical source lines before and after this change:

| Source | Before | After |
|---|---:|---:|
| `examples/last_light/game.blood` | 376 | 374 |
| `examples/views_check/four.blood` | 47 | 45 |
| `examples/vfx_check/porch.blood` | 92 | 90 |
| `examples/web_scenery/game.blood` | 72 | 69 |

The 3D starter contains no effects or effect bookkeeping, so this change adds no dependency or lines to it. Standalone GPU test drivers that manage their own stages can still hand over explicitly.

The combined ordinary FX and Scenery run checked 104 cases. An existing randomized test caught a change to empty manual handovers; preserving that behaviour made its focused rerun pass. Six new presentation cases, four source-copy cases and all sixteen focused preview and changed-snapshot cases in a real generated inspector copy pass. Removing the world's preparation call, its no-op guard or the renderer diagnostic each makes a relevant new case fail. A marked resource without `sack.Presents` is refused by name. Processor and restored-stage cases are included.

## A local drawing frame

`scene.at(place) { mut local => ... }` works with Blood's borrowing rules. It transforms the 3D draws appended by its callback on scope exit. Nested scopes compose in order, and a failing callback still leaves its partial output in the right frame. Nothing is stored in Scene and the ordinary drawing methods are unchanged. Uniform positive, negative and zero scale use the existing transform contract; a nonuniform scale is refused by the type of `Transform3.scale`, and non-finite frames are refused with `scene.at` in the diagnostic.

Models keep their keys, joints and local stretch. The renderer receives the same current and previous instance words, bounds and shadow instances as explicit world draws. Lights, cards, ribbons, fog and debug lines follow too; cameras and flat drawing stay independent.

The Skates source goes from 270 to 269 physical lines: a drawing frame replaces its manual `on` helper. Last light's beacon drawing goes from 374 to 376 lines, because the visible scope adds two lines while removing repeated world-position additions. That example is clearer in local coordinates rather than physically shorter. The 3D starter draws independent meshes and has no repeated local frame to remove.

Six core cases check nested transforms, other 3D primitives, failure cleanup, invalid scale, an allocation-free scope and interpolation between fixed steps. Focused renderer and inspector cases check motion, bounds, shadows and picking against ordinary draws. All pass, as do twelve Last light cases and six Skates cases. Disabling frame composition makes the new core cases fail. The nonuniform-scale compiler refusal and guide marker check pass.

## The mesh's visual origin

`Mesh.offset`, default zero, is measured from the entity root before its transform rotates and scales it. It is independent of model stretch. The entity, children and colliders retain their transforms. The translated draw is the one used for bounds, shadows, motion and picking. The inspector also accepts a negative uniform draw scale, which previously made mirrored models unpickable.

This adds a saved component field. Worlds containing `sack.Mesh` have a new saved shape even with offset zero, so old full snapshots refuse by name. Level text omitting the new default remains valid. The default drawing path preserves the original position bits, including negative zero; non-finite offsets are named and not drawn.

Four core cases and one inspector case pass, covering the transform, stretch independence, saved shape and round trip, default bits, invalid values, mirrored picking, selection bounds, builder surface hits and the unchanged root. A real generated builder case exposes `mesh.offset` in its catalogue, adds and duplicates rooted crowns, and saves ground-level roots with their original comment. Removing the offset application or the mirrored-picking repair makes a relevant case fail.

The new 28-line `examples/worlds_check/mesh_origin_tests.blood` shows one default offset instead of compensating every tree position in level text. Existing examples have centred colliders or already rooted file models, with no repeated visual-origin correction to remove. The 3D starter's basket uses its centre for catch distance; its 413-line template is unchanged here, preserving that rule rather than moving its gameplay root.

## Typed saved records

`save.keep_min(key, value)` and `save.keep_max(key, value)` accept ordered JSON values and return true only for the first value or a strict improvement. They use the existing typed read, old-save copy and write, with no second storage path or saved-shape change. Ties write nothing, and a call during draw returns false with its own call named in the existing save refusal.

Last light's source goes from 376 to 375 physical lines: one `keep_min` replaces reading an invented zero sentinel and a conditional write. The starter template stays at 413 lines, and the two frame-cost copies at 186 and 187: their single-line compare/read/write becomes one `keep_max` call. Both 2D and 3D starter variants use it. Swarm and Harbour already cache a best value for their HUD; their cached comparisons remain, avoiding a new save read on every step.

Seven record cases pass: signed minima, unsigned extrema, floating values, ties and worse values, an incompatible old value with its preserved copy, draw refusal, a host-entry round trip and non-finite floating values that cannot retain their type in JSON. Removing strict tie handling or reversing the maximum comparison makes a relevant case fail.

Full repository verification remains pending CI. Picture and repeated frame-cost comparisons are recorded after all four changes.
