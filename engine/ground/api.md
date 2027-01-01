# API of `ground`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Draws terrain entities in the engine's frame, with levels of detail, culled chunks, light and shadows. The comment in [`package.blood`](package.blood) says how to begin. These are the 2 types and 4
functions of the package, in the namespace `ground`.

| File | What it holds |
|---|---|
| `ground` | Terrain entities in the shared frame |
| `shaders` | `shaders` |

## `ground.blood`: Terrain entities in the shared frame

```blood
/// The ground's plain surface and its levels of detail. Colours are linear, like render.Material.
@derive(Copy)
pub struct Style {
    pub color: sack.Color = sack.Color { r: 0.24, g: 0.34, b: 0.19, a: 1.0 }
    pub roughness: f32 = 0.95
    pub detail: worlds.Detail = worlds.Detail {}
}

/// Lends terrain to ground.Show. The layer is required, so forgetting it is a compile-time error.
pub service Shelf { fn lend(terrain: sack.Store<worlds.Terrain>, transform: sack.Store<sack.Transform3>, style: Style) }

/// Shows all terrain entities at their Transform3, once per picture under platform.play_with.
/// Positive scale, rotation, edits and holes have the same placement as Part.stand_on.
pub fn show(terrain: sack.Store<worlds.Terrain>, transform: sack.Store<sack.Transform3>, style: Style = Style {}) needs { Shelf }

/// Adds terrain to the normal deferred surfaces and the sun's maps, with separate culling for every view.
/// A game without terrain gets the ordinary plan and allocates no GPU resources.
pub layer Show: render.Passes, Shelf needs { render.Passes, gpu.Driver }
```

## `shaders.blood`: `shaders`

```blood
/// `ground_vs` of `shaders/ground.slang`.
pub fn ground_vs() -> gpu.Shader

/// `ground_shadow_vs` of `shaders/ground.slang`.
pub fn ground_shadow_vs() -> gpu.Shader

/// `ground_fs` of `shaders/ground.slang`.
pub fn ground_fs() -> gpu.Shader
```
