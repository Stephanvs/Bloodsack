# Last light in the browser

Work in progress on Blood 0.0.30. Full verification belongs to CI and remains pending.

The independent Scenery proof now passes on an actual core device: all three
native pictures within 1/255, all 13 budget cases, no first-effect synchronous
pipelines, repeated redraw and clean device recovery with real-step stream
refill. [The completed effects report](scenery-browser.md) supersedes the
pending effects statements in the investigation notes below. Last light's
combined game, input and performance proof is still underway.

Explicit browser inspection now requests painted widget descriptions even when
the game chooses `aloud: .Never`. Ordinary play still requests none. Frames and
recovery redraws return six title widgets in the Last light regression, with no
spoken text and an unchanged world/time on redraw. The previous request only
followed voice/typing, so touch proofs could not locate the visible controls.
[The speech-disabled inspector result](last-light-browser/widgets-never.json)
is reproduced with `node tools/web/widgets-prove.mjs DELIVERY REPORT.json`;
the ten existing focused browser regressions also pass.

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

Further confirmed blockers, still before a complete effects picture:

- WGSL rejected twelve packed-word atomic entries after the precision macro: `move_cs`, `drop_cs`, `bear_cs`, `keep_cs`, `join_cs`, `arrive_cs`, `editor_reset_cs`, `merge_lamps_cs`, `collect_puffs_cs`, `count_box_cs`, `list_puffs_cs` and `solids_cs`. The minimal learned bank above reaches them without a burst. Vfx-local atomic word buffers and explicit loads now translate all 54 entries; all 108 native shader payloads still match the joined base byte for byte.
- Browser sprite-array mip generation refuses `browser mipmaps and blit currently require 2D textures`. The learned bank prepares its flipbooks before it plays, so this also needs no burst. The smallest host reproducer is an array texture with more than one mip followed by `g.mipmaps`.
- Both quad fragment programs fail real WGSL validation: `ddx` and `ddy` occur after the smoke-ball early return. A sphere-smoke particle beside an ordinary card suffices; the prepared bank's pipeline inventory already reaches the refusal without visible particles.

The separate native WebGPU sprite-array refusal (`WebGPU blit currently needs flat textures`) is repaired after the browser proof. The native host now checks three distinct slices across all five mips and a resized array blit (18 subresources), and the real Vfx consumer passes all 13 native WGSL/Direct3D12 budget cases. [Native evidence](scenery-browser.md#repairs-exercised-by-the-proof) records this separate backend repair. Native Direct3D12 remains the browser count oracle.

Browser array-mip readback now passes: three different slice colours through all five mips and a smaller array blit, eighteen subresources, zero texel error on baseline Edge (8 storage buffers, 4 writable textures). The eighteen existing focused host regressions also pass. After the WGSL-only derivative move, all 54 generated Vfx modules pass actual baseline Edge validation; all 108 native shader payloads still match the joined base byte for byte. Complete effects pictures, low-budget execution and recovery remain pending.

Arithmetic-key audit: `dot_of` feeds geometry, forces and lengths, rather than particle IDs or emitter slots. `divided` decomposes float bits for numerical correction; its output controls weights, normalized vectors, curve sampling and timing, not an identity hash. Random identity inputs (`scramble`, `mixed`, stage keys, slots and birth counters) stay integers. Curl noise first quantizes its position with `floor`; its WGSL path now converts that lattice cell to integer before applying the offset and hash, avoiding a float operation in the hash key. Curve table indices remain explicitly clamped. Lamp cell hashes also convert the quantized cell to integer before hashing. Count estimates can round differently, but `trim_cs` and `allot_cs` enforce the final room in integers: each birth allocation is at most `free` and `own - min(alive, own)`, and deducts that exact allocation before the next slot.

Baseline pipeline validation then exposed an optional-format assumption: the weighted particle family always prepared an RG11B10Float render target, even on a core device without `rg11b10ufloat-renderable`. It now uses the same `Gpu.supports` / `Preparation.packed_float_targets` rule as Film and the renderer: RGBA16Float when packed targets are unavailable, with the exact same specification during loading and drawing. All three focused Vfx preparation tests pass, including a driver that refuses packed pipelines. A separate baseline binding refusal remains under repair: R32Float fallback/shadow reads request filterable Float without the optional `float32-filterable` feature.

Depth sampling now follows the renderer and Outdoors conventions. Real scene/shadow attachments use the shared `DEPTH_MAP` and `DEPTH_LEVEL` WGSL types. Collision history remains the existing R32Float colour copy and uses samplerless point loads, which a direct core-Edge auto-layout/bind-group probe accepts without optional features. WebGPU's painter keeps a separate initialized Depth32 fallback for depth bindings and a filterable RGBA8 colour fallback for smoke/cloud bindings. Native fallback formats and all 108 native shader payloads stay unchanged. All 54 generated modules validate again; the three focused preparation tests also cover the matching fallback types. Full picture/binding proof remains pending.

Scenery rendering proof is still pending. The first complete inventory after the registry repair found `precise` arithmetic and packed word atomics unsupported by WGSL. A Vfx-local `VFX_PRECISE` macro follows the sea's existing contract: empty only for WGSL, native `precise` unchanged. All 108 DXIL/SPIR-V constant payloads compare byte-identically after regeneration. Translating all 54 Vfx entries together then passes 42 and names twelve remaining atomic refusals, rather than discovering them one frame at a time. Budget, identity, finite-value and picture proofs must precede acceptance.

After correcting Outdoors' core cloud-shadow map, the combined fixture exposed a collision-camera uniform mismatch before any burst. `move_cs` declares eight `Sight` records (1,408 bytes), but the no-camera path uploaded only 160 bytes, padded by the host to 256; even one actual camera supplied too little. Vfx now uploads the complete fixed-size uniform and zeroes unused records. The regression checks empty, one-camera and eight-camera bindings and their active-camera count. Actual effects pictures remain pending this repair's browser run.

`examples/last_light` is a copy of the supplied read-only game. Its original assets folder is empty. Scene geometry, terrain, particles and game sounds are defined in code; sound uses the engine's synthesized `sack/click`, `sack/boom`, `sack/hit` and `sack/jump`. The engine's existing font assets retain their own notices.

Desktop migration changes use the plain `sack.draw_meshes` call and replace the old sea box with `liquid.Sea`, lending that sea in both native and browser pictures. No browser-only game lines have been added. All twelve existing headless gameplay tests pass, including the recorded input route to a win, loss, pause, rain, pool, carrying and save/relaunch.
