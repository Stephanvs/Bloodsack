# Which boat-game lines could the engine spare?

This reviews the unchanged 219-line `last-light/game/game.blood` from the newcomer trial. Line numbers refer to that version. The shorter forms below are proposed interfaces, not existing API or implementation work in this repair. They overlap, so their possible savings should not be added together.

## Proposed shorter forms

1. **A local drawing frame, lines 149 to 154.** Four boat parts repeat `at.to_world(...)` and `rotation: at.rotation`. A form such as `scene.at(at) { mut boat => boat.model(sack.BOX, local_place, ...) }` would make every part local to one parent frame. Keep the shapes, dimensions and colours in game code. The scope must transform bounds, shadows and picking with the picture, and restore its previous frame after the callback. This is the first interface I would investigate.

2. **A mesh-local origin, lines 10 to 14 and the level's lifted tree positions.** My tree's transform was described as its root, but its centred ball did not have that origin. An optional `Mesh.offset`, for example `offset: math.Vec3.new(0.0, 2.0, 0.0)`, would let a four-metre crown sit above a root transform. The default stays zero; the entity transform, physics and parenting keep their meaning. Drawing and inspector bounds must agree. Children through the existing links can already express this, but need more entities and setup. This complements terrain-aware placement; it does not replace slice 3's work.

3. **Ownership of GPU-effect handover, lines 65 to 67, 99, 105 and 213.** `move_to_card` and the per-update `hand_over` are renderer bookkeeping that the author can forget. A proposed `fx.Part.on_card()` constructor and a presenter such as `scenery.effects(w.fx)` could own that lifecycle. Keep `fx.step3` explicit after movement, and keep the learned effect descriptions and `fx.Playing` in the game. The change must preserve CPU simulation, snapshots and multiple fixed steps before a picture. I would investigate this alongside the local drawing frame, rather than adding convenience forwards for every `Stage` method.

4. **Placing a terrain entity, lines 79 to 81.** Entity allocation, its transform and its terrain component are always installed together. A form such as `worlds.place_ground(mut w, move t, centered: centre)` would replace those calls and the manual half-width offset. It needs a standard entity kind or a static world adapter; `worlds` should not acquire hidden ownership of a game's arbitrary stores. The existing corner-origin rule remains the underlying contract. The height function in lines 73 to 78 is game data and should stay.

5. **Explicit planar steering helpers, lines 121 to 127.** The game manually maps input Y to negative world Z, preserves vertical velocity by writing only X and Z, and computes a yaw quaternion. Proposed forms are `input.move_xz()`, `body.set_horizontal(way.scale(9.0))` and `at.face_horizontal(way)`. Zero input must retain the previous facing, and horizontal velocity must retain buoyancy's Y velocity. `Transform3.look_at` already avoids constructing the quaternion directly, so part of this is discoverability rather than missing engine capability. These helpers should remain explicit choices for a planar game, not change ordinary 3D input or body defaults.

6. **A saved minimum, lines 142 to 144.** Reading a best time with the invented sentinel 99999, comparing, and writing it is repeated persistence code. A typed `save.keep_min("best-seconds", seconds)` could handle an absent entry and return whether the record improved. It must use the existing typed save and old-save handling, with no second storage path. The winning condition, displayed units and end message remain game rules. This is a smaller and more useful addition than a whole score-screen abstraction.

7. **A first matching pair, lines 134 to 135 and 112 to 115.** The game first finds a boat ID, then its transform. A callback such as `sack.first2(boat, transform) { e, _, at => ... }` would express the first entity that has both components without manually carrying an ID through two option matches. It must state its order and missing-component behaviour; it must not introduce a global player singleton. The callback also avoids returning borrowed views beyond their stores' lifetime. This is lower priority than presentation and effect ownership.

## Changes that need no new engine feature

- The `Crate` declaration in lines 17 to 22 and its unused spawn queue at line 54 can be removed from this particular game. They were declared for the builder but never placed. A new engine helper would not justify keeping them.
- The four island positions in lines 59 to 61 can be a constant fixed array, `const ISLANDS: [math.Vec3; 4] = [...]`, rather than a newly made `Vec` in every draw and fixed step. Blood already supports that.
- The fallback camera at line 108 is overwritten by the boat camera in lines 112 to 115. Once the game's boat-before-draw invariant is explicit, this fallback can go. The offset and target in line 113 remain game direction.
- The manual campfire light at line 182 should be checked against the light already included in `fx.campfire()`. Do not add a new fire wrapper merely to conceal duplicate lighting chosen by the author.
- The filtered temporary vector used only to count pickups at line 196 is an author-side sequence operation. A non-allocating count belongs in Blood's collection API, not an engine-specific pickup counter.

## Lines I would keep

The ordered terrain, buoyancy, physics and effects calls at lines 96 to 99 make the simulation order visible. A shorter automatic call would need explicit dependency rules and tests; removing four understandable calls is not sufficient reason to hide that order.

The hull dimensions, mass, islands, pickup radius, route, deadline, day progression, boat parts, harbour geometry, materials and HUD words describe this game. The stores and spawn queues state what it contains. The explicit `provide` list states which renderer layers it uses. Those are not failures merely because they take lines.

Most of the 219 lines should remain authored data and rules. The strongest opportunities are repeated coordinate frames, a visual origin that matches an authored root, and effect presentation bookkeeping. They improve the chance that the first picture is correct as well as making the source shorter.
