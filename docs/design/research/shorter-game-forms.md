# Four shorter forms for game code

This implements four proposals from [the boat-game review](newcomer-boat-shorter-forms.md), starting from joined `6ba6e9f5` with Blood 0.0.30. Terrain allocation, planar steering and first-pair queries remain proposals.

The outstanding work was rebased onto joined `571a3c4b`, including its `Vfx.play` repair for direct consumers of automatically prepared orders. The final implementation measured below is `0251fdd8`.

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

The combined ordinary FX and Scenery run checked 104 cases. An existing randomized test caught a change to empty manual handovers; preserving that behaviour made its focused rerun pass. Eight focused presentation cases, four source-copy cases and all sixteen focused preview and changed-snapshot cases in a real generated inspector copy pass. A positive split-view case also caught a diagnostic that looked for resource names instead of effect-pass names; the corrected diagnostic recognises both the first view's effect pass and later views' quad passes. A pre-aged effect started in late_update is handed over before the picture. Removing the world's preparation call, its no-op guard, preview preparation or the renderer diagnostic each makes a relevant new case fail, as does preparing before late_update. A marked resource without `sack.Presents` is refused by name. Processor and restored-stage cases are included.

## A local drawing frame

`scene.at(place) { mut local => ... }` works with Blood's borrowing rules. It transforms the 3D draws appended by its callback on scope exit. Nested scopes compose in order, and a failing callback still leaves its partial output in the right frame. Nothing is stored in Scene and the ordinary drawing methods are unchanged. Uniform positive, negative and zero scale use the existing transform contract; a nonuniform scale is refused by the type of `Transform3.scale`, and non-finite frames are refused with `scene.at` in the diagnostic.

Models keep their keys, joints and local stretch. The renderer receives the same current and previous instance words, bounds and shadow instances as explicit world draws. Lights, cards, ribbons, fog and debug lines follow too; cameras and flat drawing stay independent.

The Skates source goes from 270 to 269 physical lines: a drawing frame replaces its manual `on` helper. Last light's beacon drawing goes from 374 to 376 lines, because the visible scope adds two lines while removing repeated world-position additions. That example is clearer in local coordinates rather than physically shorter. The 3D starter draws independent meshes and has no repeated local frame to remove.

Six core cases check nested transforms, other 3D primitives, failure cleanup, invalid scale, an allocation-free scope and interpolation between fixed steps. Focused renderer and inspector cases check motion, bounds, shadows and picking against ordinary draws. All pass, as do twelve Last light cases and six Skates cases. Disabling frame composition makes the new core cases fail. The nonuniform-scale compiler refusal and guide marker check pass.

## The mesh's visual origin

`Mesh.offset`, default zero, is measured from the entity root before its transform rotates and scales it. It is independent of model stretch. The entity, children and colliders retain their transforms. The translated draw is the one used for bounds, shadows, motion and picking. The inspector also accepts a negative uniform draw scale, which previously made mirrored models unpickable.

This adds a saved component field. Worlds containing `sack.Mesh` have a new saved shape even with offset zero, so old full snapshots refuse by name. Level text omitting the new default remains valid. The default drawing path preserves the original position bits, including negative zero; non-finite offsets are named and not drawn.

Four core cases and one inspector case pass, covering the transform, stretch independence, saved shape and round trip, default bits, invalid values, mirrored picking, selection bounds, builder surface hits and the unchanged root. A real generated builder case exposes `mesh.offset` in its catalogue, adds and duplicates rooted crowns, and saves ground-level roots with their original comment. Removing the offset application or the mirrored-picking repair makes a relevant case fail.

After rebasing onto the new terrain placer, clearance also includes the rotated and scaled mesh offset before comparing the prop's bottom with its collider. A new case failed at -2 instead of 0 without this integration, then passed for a rooted crown, collider minimum, rotated scale and negative scale. The surface-hit test now supplies the world required by the joined placement API.

The new 28-line `examples/worlds_check/mesh_origin_tests.blood` shows one default offset instead of compensating every tree position in level text. Existing examples have centred colliders or already rooted file models, with no repeated visual-origin correction to remove. The 3D starter's basket uses its centre for catch distance; its 413-line template is unchanged here, preserving that rule rather than moving its gameplay root.

## Typed saved records

`save.keep_min(key, value)` and `save.keep_max(key, value)` accept ordered JSON values and return true only for the first value or a strict improvement. They use the existing typed read, old-save copy and write, with no second storage path or saved-shape change. Ties write nothing, and a call during draw returns false with its own call named in the existing save refusal.

Last light's source goes from 376 to 375 physical lines: one `keep_min` replaces reading an invented zero sentinel and a conditional write. The starter template stays at 413 lines, and the two frame-cost copies at 186 and 187: their single-line compare/read/write becomes one `keep_max` call. Both 2D and 3D starter variants use it. Swarm and Harbour already cache a best value for their HUD; their cached comparisons remain, avoiding a new save read on every step.

Seven record cases pass: signed minima, unsigned extrema, floating values, ties and worse values, an incompatible old value with its preserved copy, draw refusal, a host-entry round trip and non-finite floating values that cannot retain their type in JSON. Removing strict tie handling or reversing the maximum comparison makes a relevant case fail.

## Picture and frame-cost method

The before executable uses joined `6ba6e9f5`; the after executable uses `0251fdd8`. Both build `last_light.pictures.main` for release with Blood 0.0.30. The case is rain, seed 4, at 1280 by 720. Pictures use the same exact frame and are captured separately from timing.

Before collecting timing samples, the comparison bound is set at a 5% increase in median frame cost. Three pairs alternate before/after, after/before, before/after. Each executable warms for 210 frames, then collects 120 CPU frame samples and 60 hardware GPU frame samples through the existing native Vulkan witness. Queue idle and query readback stay outside the measured CPU interval. Every run must have zero pipeline misses. Per-run medians and the median of those three medians are reported; this is one example, not a bound for every game.

The before and after PNG files are byte-identical, with SHA256 `902c43d3fc5fd96c6f8c39a5575fbbd5b9d10ccb2252e6cdc27b5134835fc662`. [The common picture](shorter-game-forms/rain.png) and [all samples](shorter-game-forms/results.json) are retained.

| Frame cost | Before median, ms | After median, ms | Range of before run medians | Range of after run medians |
|---|---:|---:|---:|---:|
| CPU | 1.459 | 1.549 | 1.410 to 1.539 | 1.348 to 1.892 |
| Hardware GPU | 2.493 | 2.489 | 2.486 to 2.493 | 2.487 to 2.491 |

All six runs had zero pipeline misses. GPU median cost differs by -0.16%, within the predeclared 5% regression bound. CPU medians differ by +6.14%, with paired changes of +9.82%, +29.68% and -12.44%. The CPU bound is not established by these inconsistent samples. The earlier series had the opposite aggregate CPU direction, so neither series supports a speedup claim.

An additional [five-pair CPU-affinity diagnostic](shorter-game-forms/controlled-cpu.json) restricted only the test children to the same two allowed logical processors. Its CPU medians were 1.230 and 1.211 ms, a -1.50% difference, but constraining driver workers also produced large GPU stalls. It is not the normal rendering configuration and does not resolve a fine CPU-overhead bound. Those samples are retained rather than selected as a passing frame-time result. The ordinary GPU frame cost and picture agree; the claim of no measurable added CPU cost remains unproven. There is no new browser measurement.

## Final checks

| Check | Result |
|---|---|
| Core package | 505 passed |
| Renderer package | 193 passed |
| Inspector package | 94 passed |
| Tool package | 187 passed, one Linux-only skip |
| FX and Scenery packages | 106 passed |
| Native GPU VFX example package | 45 passed through the approved card runner, including direct play between fixed steps |
| Earlier real generated inspector proofs | 16 focused preview and changed-snapshot cases passed; rooted-crown builder catalogue, Add and Duplicate case passed |
| Changed examples | 12 Last light and six Skates cases passed; the changed Last light win/relaunch case passed again; rooted-tree level example passed |
| Freshly generated 3D starter | Four tests passed |
| Guide and API | Moving-smoke program passed; all markers and generated API checks passed |
| Compiler refusals | Missing Presents implementation and nonuniform frame scale both refused by name |

The core, renderer, inspector, FX/Scenery and tool package counts are final runs on the rebased source. A freshly generated 3D starter passed its four cases again there. Other focused proofs were run alongside their changes, and their counts overlap package counts. Tests ran locally in two sequential lanes at most. GPU pictures and timing used the approved runner, with hidden windows and no audio device or desktop input. Full repository and platform verification remain pending CI.
