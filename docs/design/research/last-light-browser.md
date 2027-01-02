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

## Candidate and source

`examples/last_light` is a copy of the supplied read-only game. Its original assets folder is empty. Scene geometry, terrain, particles and game sounds are defined in code; sound uses the engine's synthesized `sack/click`, `sack/boom`, `sack/hit` and `sack/jump`. The engine's existing font assets retain their own notices.

Desktop migration changes use the plain `sack.draw_meshes` call and replace the old sea box with `liquid.Sea`, lending that sea in both native and browser pictures. No browser-only game lines have been added. All twelve existing headless gameplay tests pass, including the recorded input route to a win, loss, pause, rain, pool, carrying and save/relaunch.
