# Last light in the browser

Work in progress on Blood 0.0.30. Full verification belongs to CI and remains pending.

## Confirmed blockers, worst first

1. **Scenery prevented the browser program from building.** On joined `cf244dc5`, the layer table omitted `scenery.Scenery`. The generator reported that omission, copied the ordinary `scenery.show` loan, then the compiler refused it as an undeclared `scenery` dependency in generated `sack_probe.frame` and `redraw`. This happened before any combined picture. The smallest source that triggers the omission is:

   ```blood
   namespace camp
   @derive(sack.World)
   pub struct World { pub ids: sack.Entities = sack.Entities.new() }
   impl sack.Game for World {
       fn start(mut _cx: sack.Ctx) -> World { World {} }
       fn draw(_w: World, mut cx: sack.Ctx) { cx.scene.model(sack.BOX, sack.Transform3 {}) }
   }
   pub fn main() -> u8 needs { platform.Computer } {
       provide { platform.Native, scenery.Scenery } {
           platform.play_with<World>("camp", platform.DesktopOptions {}) { _w => scenery.show(scenery.Shown {}) }
       }
   }
   ```

   Its package depends on `sack`, `platform` and `scenery`. Build it with `sack build <folder> --web`. An empty loan suffices: no effect or external asset is needed. The regression in `tools/sack/web_layers_tests.blood` constructs this entry, checks the generated dependency and retained handles, and ensures games that omit Scenery still pay nothing for it. `engine/scenery/kept_tests.blood` checks card and story retention, per-scope fresh loans and closed handles.

2. **The registry stopped at Scenery's helper package.** After retention was added, Last light built (10.1 MB) but its first effects pass refused `vfx.begin_cs` as outside the reachable registry. The selected Scenery layer calls factories through `engine/vfx`; shader discovery followed functions only in the layer's own folder, so it never reached that layer from the shader. The smallest example above needs only a `fx.Stage` field, one learned `fx.sparks()` moved to the card, `stage.hand_over()` in update and `scenery.Shown { effects: .Some(w.stage) }` instead of the empty loan. The generated registry omits `vfx.begin_cs` even with no visible particles. The repair lets a table row name helper folders to traverse while only selected layer folders remain roots. A regression follows this exact two-edge call graph and checks that a game without Scenery does not traverse Vfx.

## Candidate and source

Scenery rendering proof is still pending. The first complete inventory after the registry repair found `precise` arithmetic and packed word atomics unsupported by WGSL. A Vfx-local `VFX_PRECISE` macro follows the sea's existing contract: empty only for WGSL, native `precise` unchanged. All 108 DXIL/SPIR-V constant payloads compare byte-identically after regeneration. Translating all 54 Vfx entries together then passes 42 and names twelve remaining atomic refusals, rather than discovering them one frame at a time. Budget, identity, finite-value and picture proofs must precede acceptance.

`examples/last_light` is a copy of the supplied read-only game. Its original assets folder is empty. Scene geometry, terrain, particles and game sounds are defined in code; sound uses the engine's synthesized `sack/click`, `sack/boom`, `sack/hit` and `sack/jump`. The engine's existing font assets retain their own notices.

Desktop migration changes use the plain `sack.draw_meshes` call and replace the old sea box with `liquid.Sea`, lending that sea in both native and browser pictures. No browser-only game lines have been added. All twelve existing headless gameplay tests pass, including the recorded input route to a win, loss, pause, rain, pool, carrying and save/relaunch.
