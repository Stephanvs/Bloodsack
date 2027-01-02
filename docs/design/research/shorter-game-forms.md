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

Full repository verification remains pending CI. Picture and repeated frame-cost comparisons are recorded after all four changes.
