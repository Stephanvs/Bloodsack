# A glaze of the game's own: accepted plan

Choose **Slang functions with generated typed Blood parameters**. A graph adds a node/type API and generator before ordinary arithmetic becomes simpler; it can emit this contract later. The coordinator approved this direction on 31 December 2026. Milestone (a), sprite colour and glow, is described by the current [glazes API](../../engine/glazes/README.md). The model, coverage, deformation and reload examples below remain future design, not implemented APIs.

`Values` permits sixteen scalar lanes; `Textures` two engine handles. Reflection generates named Blood fields. Sampling supplies gradients/LOD and colour-space handling for fragments, compute and rays.

```hlsl
// glazes/ember.sprite.slang
#include "sack/glaze.slangh"
struct Values { float heat; };
struct Textures { ColourTexture grain; };
void sprite(SpriteIn i, Values p, Textures t, inout SpriteSurface s)
{
    float q = glaze_sample(t.grain, i).r;
    s.colour *= float3(1, 0.6, 0.2);
    s.glow += p.heat * q * float3(2, 0.3, 0.02);
}
```

```hlsl
// glazes/leaf.model.slang
#include "sack/glaze.slangh"
struct Values { float sway; float phase; };
struct Textures { DataTexture mask; DataTexture bumps; };
float3 deform(DeformIn i, Values p) // optional; object-space offset
{
    return float3(p.sway * saturate(i.position.y) *
                  sin(i.time + i.position.y * 2 + p.phase), 0, 0);
}
float coverage(CoverageIn i, Values p, Textures t) // optional
{
    return i.alpha * glaze_sample(t.mask, i.uv).r;
}
void surface(SurfaceIn i, Values p, Textures t, inout ModelSurface s)
{
    s.colour *= float3(0.6, 1, 0.35);
    s.normal = normalize(glaze_sample(t.bumps, i.uv).rgb * 2 - 1);
    s.roughness = 0.8;
    s.glow += 0.02 * s.colour;
}
```

Surfaces start with the existing sprite/glTF material; normals are tangent-space. Models also expose metallic. Optional `coverage` supplies the same cut-out function to the picture, lamp/sun/far maps, 2D occlusion and rays; default coverage stays unchanged. Model cut-outs test at 0.5. Custom glass is outside the first contract.

The future immediate forms were sketched as follows. The implemented sprite API is entity-first: a generated `sack.Component` sits beside Sprite/Transform2, one `glazes.bind(store, mut scene)` precedes the ordinary drawing, and `package_glazes.Ready` prepares the package at load. Immediate sprite drawing remains available as `glazes.sprite`.

```blood
namespace demo

@derive(sack.World)
pub struct Demo { pub ids: sack.Entities = sack.Entities.new() }

impl sack.Game for Demo {
    fn start(mut cx: sack.Ctx) -> Demo { Demo {} }
    fn draw(w: Demo, mut cx: sack.Ctx) {
        cx.scene.look(math.Vec3.new(0.0, 1.5, 4.0), math.Vec3.ZERO)
        cx.scene.sun(math.Vec3.new(-0.4, -1.0, -0.3))
        let ember = game_glazes.Ember {
            heat: 0.7, grain: sack.Image { path: "grain.png" }
        }
        ember.sprite(mut cx, sack.Sprite { image: sack.Image { path: "ember.png" } },
                     sack.Transform2 {}, key: 1)
        let leaf = game_glazes.Leaf {
            sway: 0.04, phase: 1.3, mask: sack.Image { path: "mask.png" },
            bumps: sack.Image { path: "bumps.png" }
        }
        leaf.model(mut cx, sack.Model { path: "leaf.glb" },
                   sack.Transform3 {}, key: 2, max_move: 0.08)
    }
}

pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native, game_glazes.Ready } { platform.play<Demo>("demo") }
}
```

Typed draws add a side table; ordinary instance layouts stay unchanged. Fields/textures vary per entity. `max_move` expands bounds; excess displacement is clamped and reported. Deformation and normals are cached once for all passes/rays; previous values/geometry supply motion. Parameter/texture changes invalidate dependent caches; far maps follow the existing bounded-sway rule. Deformed/procedural-cutout models use ordinary geometry initially; opaque surface hooks share cluster resolve. Physics stays unchanged.

**Build/reload.** `sack run/bake/pack` and web builds discover `glazes/*.sprite.slang`/`*.model.slang` in reachable packages before Blood compilation. Generate `game_glazes`, a manifest, DXIL/SPIR-V/MSL/WGSL; hash source/includes/compiler/ABI. No looks: no Slang lookup, dependency, payload, GPU call or extra instance bytes. Missing tools name `sack shaders install` for pinned, verified developer-cache downloads. Includes/source maps preserve `file:line:column` through target validation. Pack includes payloads; players need no Slang. Watch includes too; build and prepare before swapping at a frame boundary. Failure keeps the last good version.

**Passes/preparation.** Custom models fill existing surface buffers, retaining engine light/fog/composition. Cache by code hash, pass role and existing raster state, independent of parameters/textures/views/cascades. Preserve sprite ordering; texture changes split batches. Sprite normals need directional lamp data in the optional path. Rays/bounce use one generated look-ID switch per game. Finite variants, buffers and textures enter slice 8's preparation hook; WebGPU creation is asynchronous. Keep loading/last-good output until ready; drawing creates no pipeline.

**Limits/proof.** No custom entry points/passes/bindings, storage writes, unbounded loops/recursion, implicit derivatives, scene reads or lighting. Deformation reads position/time/values; coverage cannot read camera/time. First prove typed reflection, original-line errors, consistent shadows/rays, prepared first use, and default-game pixels/calls/bytes/timing on all four backends, including actual Metal rendering.

Public documentation only: [Godot canvas hooks](https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/canvas_item_shader.html), [spatial outputs](https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/spatial_shader.html), [per-instance limits](https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/shading_language.html#per-instance-uniforms), and [Bevy material extensions](https://docs.rs/bevy/latest/bevy/pbr/trait.MaterialExtension.html). Godot supports small hooks; instance uniforms exclude textures. Bevy's separate prepass/deferred/meshlet hooks favour generating all roles from one contract. Documentation only; no external engine source.
