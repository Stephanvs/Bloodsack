# API of `ground`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Draws terrain entities in the engine's frame, with levels of detail, culled chunks, light and shadows. The comment in [`package.blood`](package.blood) says how to begin. These are the 4 types and 26
functions of the package, in the namespace `ground`.

| File | What it holds |
|---|---|
| `ground` | Terrain entities in the shared frame |
| `shaders` | `shaders` |
| `shaders_2` | `shaders_2` |
| `weights` | `weights` |

## `ground.blood`: Terrain entities in the shared frame

```blood
/// The ground's plain surface and its levels of detail. Colours are linear, like render.Material.
pub struct Style {
    pub color: sack.Color = sack.Color { r: 0.24, g: 0.34, b: 0.19, a: 1.0 }
    pub roughness: f32 = 0.95
    pub detail: worlds.Detail = worlds.Detail {}
    /// Up to four ground materials. Empty keeps the plain surface and its cheaper shader.
    pub layers: Vec<Layer> = []
    /// The second material takes over above this local height in metres, with a soft transition.
    pub high: f32 = 12.0
    pub height_fade: f32 = 4.0
    /// The third material is rock on steep ground. Angles are in degrees.
    pub steep: f32 = 40.0
    pub slope_fade: f32 = 12.0
    /// Height or brightness blend width. Smaller leaves more of each material's detail at the seam.
    pub blend: f32 = 0.2
}

/// A repeating ground surface. Image paths are relative to the game's assets, loaded by the normal host.
/// With no pictures its colour and a flat normal still work. Colour maps are sRGB; normals are data.
@derive(Eq)
pub struct Layer {
    pub picture: str = ""
    pub normal: str = ""
    /// Optional linear height in red. Without it, colour brightness chooses the detailed seam.
    pub height: str = ""
    pub color: sack.Color = sack.Color.WHITE
    pub roughness: f32 = 0.9
    /// Width of one repetition in world metres. Turned samples grow with the pixel footprint.
    pub size: f32 = 4.0
}

/// Lends terrain to ground.Show. The layer is required, so forgetting it is a compile-time error.
pub service Shelf {
    fn lend(terrain: sack.Store<worlds.Terrain>, transform: sack.Store<sack.Transform3>, style: Style)
    fn lend_pages(terrain: sack.Store<worlds.GroundStream>, transform: sack.Store<sack.Transform3>, style: Style)
}

/// A terrain store that can be lent to Show. Both views borrow their original store without copying it.
pub trait Shown {
    /// The ordinary terrain store, when this is one.
    fn ordinary(terrain: Self) -> Option<view sack.Store<worlds.Terrain>> from { terrain };
    /// The paged terrain store, when this is one.
    fn paged(terrain: Self) -> Option<view sack.Store<worlds.GroundStream>> from { terrain };
}

/// Shows all ordinary or paged terrain entities at their Transform3, once per picture under platform.play_with.
/// Positive scale, rotation, edits and holes have the same placement as Part.stand_on.
/// Bodies on paged land also need `phys.stand_on_pages(mut land, transform)` before each physics step.
pub fn show<T: Shown>(terrain: T, transform: sack.Store<sack.Transform3>, style: Style = Style {}) needs { Shelf }

/// Adds terrain to the normal deferred surfaces and the sun's maps, with separate culling for every view.
/// A game without terrain keeps the ordinary drawing plan and no terrain buffers; its pipeline inventory goes last.
pub layer Show: render.Passes, Shelf needs { render.Passes, gpu.Driver, render.LayerState }

/// Keeps ground.Show uploads and material images across separate host frame calls.
pub fn keep_ground() -> u64 fails { gpu.Error }

/// Releases kept ground.Show state after its GPU and provide scopes have closed.
pub fn drop_ground(kept: u64)
```

## `shaders.blood`: `shaders`

```blood
/// `ground_data_fs` of `shaders/copy.slang`.
pub fn ground_data_fs() -> gpu.Shader

/// `ground_vs` of `shaders/ground.slang`.
pub fn ground_vs() -> gpu.Shader

/// `ground_shadow_vs` of `shaders/ground.slang`.
pub fn ground_shadow_vs() -> gpu.Shader

/// `ground_fs` of `shaders/ground.slang`.
pub fn ground_fs() -> gpu.Shader

/// `ground_inline_instances_vs` of `shaders/inline_instances.slang`.
pub fn ground_inline_instances_vs() -> gpu.Shader

/// `ground_inline_instances_shadow_vs` of `shaders/inline_instances.slang`.
pub fn ground_inline_instances_shadow_vs() -> gpu.Shader

/// `ground_instances_vs` of `shaders/instances.slang`.
pub fn ground_instances_vs() -> gpu.Shader

/// `ground_instances_shadow_vs` of `shaders/instances.slang`.
pub fn ground_instances_shadow_vs() -> gpu.Shader

/// `ground_layer_fs` of `shaders/layers.slang`.
pub fn ground_layer_fs() -> gpu.Shader

/// `ground_mean_fs` of `shaders/means.slang`.
pub fn ground_mean_fs() -> gpu.Shader

/// `ground_page_inline_instances_vs` of `shaders/page_inline_instances.slang`.
pub fn ground_page_inline_instances_vs() -> gpu.Shader

/// `ground_page_inline_instances_shadow_vs` of `shaders/page_inline_instances.slang`.
pub fn ground_page_inline_instances_shadow_vs() -> gpu.Shader

/// `ground_page_instances_vs` of `shaders/page_instances.slang`.
pub fn ground_page_instances_vs() -> gpu.Shader

/// `ground_page_instances_shadow_vs` of `shaders/page_instances.slang`.
pub fn ground_page_instances_shadow_vs() -> gpu.Shader

/// `ground_pages_layer_fs` of `shaders/page_layers.slang`.
pub fn ground_pages_layer_fs() -> gpu.Shader

/// `ground_pages_mean_fs` of `shaders/page_means.slang`.
pub fn ground_pages_mean_fs() -> gpu.Shader

/// `ground_page_probe_cs` of `shaders/page_probe.slang`.
pub fn ground_page_probe_cs() -> gpu.Shader
```

## `shaders_2.blood`: `shaders_2`

```blood
/// `ground_pages_top_layer_fs` of `shaders/page_top_layers.slang`.
pub fn ground_pages_top_layer_fs() -> gpu.Shader

/// `ground_pages_vs` of `shaders/pages.slang`.
pub fn ground_pages_vs() -> gpu.Shader

/// `ground_pages_shadow_vs` of `shaders/pages.slang`.
pub fn ground_pages_shadow_vs() -> gpu.Shader

/// `ground_pages_fs` of `shaders/pages.slang`.
pub fn ground_pages_fs() -> gpu.Shader

/// `ground_top_layer_fs` of `shaders/top_layers.slang`.
pub fn ground_top_layer_fs() -> gpu.Shader
```

## `weights.blood`: `weights`

```blood
/// The four surface weights at a terrain-local place, before picture-height blending. Cell paint
/// blends between cell centres; unpainted cells use the same height and slope rules as the shader.
/// Layer zero is low ground, one is high ground, two is steep rock, and three is paint only.
pub fn weights(t: worlds.Terrain, x: f32, z: f32, style: Style) -> math.Vec4
```
