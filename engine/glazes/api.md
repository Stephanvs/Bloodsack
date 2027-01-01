# API of `glazes`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Sprite functions written in Slang, with generated component fields and the engine's drawing, light and ordering. The comment in [`package.blood`](package.blood) says how to begin. These are the 3 types and 3
functions of the package, in the namespace `glazes`.

| File | What it holds |
|---|---|
| `sprites` | `sprites` |

## `sprites.blood`: `sprites`

```blood
/// Implemented by the sprite components that `sack` generates.
pub trait Sprite {
    /// The generated code's identity, independent of these fields and textures.
    fn program(p: Self) -> u64
    /// Up to sixteen float lanes, packed without uniform-buffer padding.
    fn numbers(p: Self) -> [f32; 16]
    /// Zero, one or two colour images, in declaration order. An empty path samples white.
    fn images(p: Self) -> Vec<sack.Image>
}

/// Applies the generated component to its entities before the ordinary `sack.draw_sprites`. Call once for the whole store.
/// Several component stores may be bound before the one ordinary draw; an entity may have only one glaze.
pub fn bind<T: Sprite + Storable>(store: sack.Store<T>, mut scene: sack.Scene)

/// Draws an immediate sprite with the same generated values, without creating an entity.
pub fn sprite<T: Sprite>(p: T, mut scene: sack.Scene, original: sack.Sprite, place: sack.Transform2)

/// One precompiled program in the generated catalog. A player never needs Slang.
pub struct Program { pub id: u64, pub vertex: gpu.Shader, pub fragment: gpu.Shader, pub source: str = "", pub revision: str = "" }

/// Builds a generated catalog entry. Shader bodies are kept only when the game uses this catalog.
pub fn compiled(id: u64, vertex_dxil: Vec<u8>, vertex_spirv: Vec<u8>, vertex_wgsl: str, vertex_msl: str, fragment_dxil: Vec<u8>, fragment_spirv: Vec<u8>, fragment_wgsl: str, fragment_msl: str, source: str = "", revision: str = "") -> Program

/// Generated parameterless providers append their programs here. No function value crosses an inline game hook.
pub service Catalog default NoCatalog {
    /// The generated package's preparation pass name.
    fn name() -> str;
    /// The package's finite programs, requested only during preparation.
    fn programs() -> Vec<Program>;
}

/// An ordinary game supplies no custom programs.
pub layer NoCatalog: Catalog

/// The generated Ready bundle uses this load pass for its plain-data catalog.
pub layer Prepared: render.Passes, render.Prepares needs { render.Passes, render.Prepares, gpu.Driver, Catalog }
```
