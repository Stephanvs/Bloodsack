# Sprite glazes

A glaze changes a sprite's colour and glow. The sprite keeps its image, alpha, atlas part, transform, blend, layer order and ordinary lamp lighting. It is an optional package; an ordinary game needs no shader compiler or shader payload.

In a game made by `sack new`:

```sh
sack add glazes
```

Put this in `game/glazes/ember.sprite.slang`:

```hlsl
#include "sack/glaze.slangh"
struct Values { float heat; };
struct Textures { ColourTexture grain; ColourTexture bands; };
void sprite(SpriteIn i, Values p, Textures t, inout SpriteSurface s)
{
    s.colour *= 0.25 + 0.75 * glaze_sample(t.grain, i).r;
    s.glow += p.heat * glaze_sample(t.bands, i).g * float3(1, 0.2, 0.02);
}
```

`sack shaders` generates `game/glazes.blood`. `sack run`, `check`, `pack`, `shot` and browser builds do this too. When Slang is missing, the message names `sack shaders install`; that explicit command installs the pinned, checksum-verified Windows compiler into the project. On other developer hosts set `SLANGC` to Slang v2026.24.2. DXIL also needs DXC, found in the Windows SDK or the folder named by `DXC_DIR`. A current generated file and a packed player need no compiler. Commit the generated companion with the source.

For a package named `my_game`, the component is `my_game_glazes.Ember`. Put its store in the world and the value beside an entity's ordinary sprite and transform:

```blood
pub ember: sack.Store<my_game_glazes.Ember> = sack.Store.new()

w.ember.add(e, my_game_glazes.Ember {
    heat: 0.7
    grain: sack.Image { path: "grain.png" }
    bands: sack.Image { path: "bands.png" }
})
```

In `draw`, bind the store before the usual sprite drawing:

```blood
glazes.bind(w.ember, mut cx.scene)
sack.Unbound_for_draw_sprites(mut cx.run, w.transform, w.sprite, mut cx.scene)
```

Several glaze stores may be bound before that one draw. An entity may have one glaze; a duplicate is named in the scene's problems. A sprite uses either a built-in `Paint` or a glaze; combining them names the conflict. Binding follows the ordinary sprite traversal, including sprites with no glaze. The generated component has the normal save and inspector fields, so `sack run --inspect` can edit its numbers.

Prepare the package's finite catalog in `main`:

```blood
provide { platform.Native, my_game_glazes.Ready } {
    platform.play<World>("my_game")
}
```

Keep the game's other providers there too. Each package with glazes has its own catalog. Immediate drawing is `glazes.sprite(value, mut cx.scene, sprite, transform)`; it uses the same program and parameters.

`Values` holds at most sixteen float lanes: `float` becomes `f32`, and `float2/3/4` becomes `math.Vec2/3/4`. Numeric defaults are zero; non-finite fields are sent as zero. `Textures` holds at most two `ColourTexture` fields, generated as `sack.Image`; empty paths sample white. Their RGB is sampled in linear light from sRGB images. These are colour textures, not data or normal maps.

`SpriteIn` supplies atlas UVs, their gradients, pixel position and seconds since the start. Pass it to `glaze_sample` to keep filtering defined even inside a branch. `SpriteSurface.colour` is the unpremultiplied linear colour of the ordinary sprite. `glow` starts at zero and is added after lamps. Alpha and shadow-mask coverage remain those of the original sprite. Authored hooks permit arithmetic and helper functions, with no loops, derivatives, entry points, custom bindings, storage writes or scene reads. Slang errors and hook-signature errors name the original source and line.

`sack run --watch` compiles changed sprite sources and quoted includes while the game keeps running. The host reads a whole successful delivery on its file thread, prepares all blend variants, then switches them between frames. A compile error or failed pipeline keeps the last good program. Changes to numeric fields, their order or texture fields need a restart, named by the running game, so saved component values never get a different meaning. This also works with `--inspect` and `--profile`. Packed players do not need or invoke Slang; a developer running an executable directly can compile a changed source separately with `sack shaders`.

Direct3D 12, SDL Vulkan, native Vulkan and WebGPU use generated DXIL, SPIR-V and WGSL. Generated Metal source is ready for the Mac job; a Windows translation does not prove Metal rendering. `sack shot` reports that it omits custom colour and glow and uses the ordinary sprite. Normals, custom coverage, model surfaces and deformation are later milestones.

See [the example](https://github.com/Stephanvs/Bloodsack/blob/main/examples/glaze_check/main.blood) for two colour textures, per-entity values and lamps.

`python tools/sack/glaze_smoke.py` checks the newcomer path through real native and browser builds. It leaves an isolated game in `build`, needs Slang and opens no graphics device. A compiler check alone is not enough for this path.

`python tools/sack/glaze_watch_smoke.py PATH_TO_SACK` checks source edits, an include edit, failed compilation, incompatible fields and recovery in one hidden, silent running game. It restores the example's authored files and keeps its comparison pictures in `.scratch`. `blood run glaze_check.showcase.main -- --frames 4 --png room.png` saves the captioned room with original pixel art drawn in code, one lamp and the same robot plain, ember-glazed and holographic.

`Ready` also contributes to `render.Passes.prepare`. Programs named by the first scene go First and unused programs go Last. The ordinary load pass installs only programs actually used by that picture; a title with no glazed sprite does not force the rest to compile. Preparation and drawing share all three blend specifications in the device cache.
