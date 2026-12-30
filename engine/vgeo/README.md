# vgeo

Virtualized geometry on the GPU. A scene can hold hundreds of millions of triangles. Each frame draws about one per pixel, chosen by how large their error looks. `engine/clusters` prepares the meshes and is the CPU reference for every decision.

## Draw a mesh

```blood
let g = vgeo.Renderer.open(mut gpu, width: 2560, height: 1440)?
defer g.close(gpu)
let rock = g.scene.add(clusters.pack(clusters.build(clusters.prepare(mesh))?)?)?
let one = g.scene.place(rock, clusters.Placement { pos: math.Vec3.new(0.0, 0.0, -5.0) })?

// Each frame:
g.scene.move_to(one, somewhere)?
let c = gpu.commands()?
let drawn = try g.draw(mut gpu, mut c, vgeo.Camera.looking(eye, target, width: 2560.0, height: 1440.0))
c.submit()?
```

- `g.surface` then holds colour, normal, roughness, emission, motion and a stable key for every pixel. A lighting pass reads these and no geometry.
- `Lens.threshold` is the largest error in pixels. The default is 0.9.
- `Renderer.draw_shadow` draws the scene for a sun or for any other camera with a forward depth.
- `Follower.sync` keeps a scene equal to the `clusters.Shown` components of a world.
- `Renderer.paint` colours clusters, levels, triangles, copies or blending. `Renderer.choose_for` holds the choice still while the camera flies on.

## Build once

Building a mesh takes seconds, and reading a built one takes milliseconds. A tool writes the bytes, and the game loads them.

```blood
let bytes = clusters.pack(clusters.build(clusters.prepare(mesh))?)?.bake()   // in a tool
let rock = g.scene.add(clusters.unbake(bytes)?)?                             // in the game
```

A mesh of a million triangles builds in about 3 seconds on 32 threads with `build_parallel`, takes 18 MB in a file, and reads back in 0.3 seconds. Bytes that are damaged or come from another version are refused with a reason.

## Materials

```blood
let set = g.add_textures(vgeo.Textures { colors, normals, mixes, glows, sampler })?
let bark = g.scene.material(set: set, color_layer: .Some(0), normal_layer: .Some(0))
let leaf = g.scene.material(set: set, color_layer: .Some(1), cutoff: .Some(0.5))
let tree = g.scene.add(packed, [bark, leaf])?
```

- A set is four texture arrays. Materials with textures of another size go in another set. There can be 32.
- `cutoff` makes holes where the alpha of the colour is lower. Such a surface shows both sides.
- `mips_with_holes` makes the smaller copies of a leaf texture so that far leaves stay as dense as near ones.

## Leaves, grass and rubble

Parts that hang on nothing cannot join, so `clusters.build` lets some go on each coarser level and grows the others until they cover as much as before. A leaf goes when it looks about two pixels large. `clusters.Options.loose` chooses another way, and `loose_size` an earlier moment.

## Things that move

```blood
g.scene.pose(figure, joints)?      // one clusters.Joint per joint of the mesh
```

`clusters.Joint` has the three rows of a matrix from the mesh at rest to the pose. `anim` calls them `Animator.skin`. `clusters.Mesh.bind` gives a vertex up to four joints. A copy keeps its pose until the next call, and the picture holds the motion of every pixel.

`Placement.stretch` makes a copy longer or shorter along each axis.

## Loading

A scene that fits in `Options.pool_bytes` loads by itself. A larger one streams: `draw` reads back which pages were missing, without waiting, and loads them for where the camera is and where it will be. Coarser clusters fill in meanwhile, so there is never a hole.

## Room for the clusters of a frame

`Options.capacity` says how long the lists of a frame are. When one is too short, the picture gets coarser and never has a hole. Read `g.lists.report(gpu)?` in a tool to see it: `coarse_frames` counts such frames, `pressure` is above 1 while detail is held back, and `wanted` is the `Capacity` that this frame needed. The first frame after `open` needs the most, because no last frame hides anything yet.

## What a frame does

1. `begin` puts the camera into the space of every copy. All later decisions read these numbers, so clusters of a group always agree.
2. `select` walks the search trees and lists the clusters to draw. What the last frame's depth pyramid hides waits for the late half.
3. `draw` draws the list with one indirect call, and cut-out clusters with one more per texture set. The vertex shader reads the packed pages, bends them, and blends them into the coarser level.
4. `build_pyramid` keeps the farthest depth of every square of the picture.
5. `select` and `draw` run again for what waited. Then the pyramid is built for the next frame.
6. `resolve` rebuilds the surface from the visibility buffer, once per texture set over the tiles that show it.

Each is a plain function over the device, the commands and named buffers. `Renderer.draw` shows the order.

## Why the detail does not pop

Every vertex knows which vertex it becomes in the coarser level. While the error of that level nears the threshold, all clusters of a group slide their vertices there together. At the switch both levels are the same surface.

## Promises, and the tests behind them

| Promise | Test |
|---|---|
| The GPU chooses exactly the clusters of the CPU reference, also bent, stretched and with holes | `select_tests.blood`, on both backends |
| Occlusion culling changes no depth bit, also after jumps and with moving and bending things | `select_tests.blood` |
| The surface equals ordinary drawing, with every kind of texture, bent and stretched | `surface_tests.blood` |
| A full list or a missing page gives coarser geometry and no hole | `select_tests.blood` |
| A fully blended group is triangle for triangle the level that replaces it | `examples/clusters_check/pack_tests.blood` |

The tests are in `examples/vgeo_check`. Its program flies through a canyon, a forest and a crowd, and measures time and quality.

## What a shadow pass needs from here

A map with one size of texel ends somewhere, and the shadow ends with it. A renderer fixes that with cascades. For each one it opens `Lists` of the cascade's size, makes a `Camera` with a parallel view and a forward depth, and calls `begin`, `select` with `.Early`, and `draw_shadow`. `Camera.sun` shows how to make one.

- The detail follows the texels of each cascade by itself, because `View.scale` counts them.
- Casters between the sun and the cascade must stay. `Slab.near` keeps what is behind the eye when it is left at its default. The caller then clamps depth in front of the map.
- All views of a frame read one `Geometry`. Only the main camera asks for pages, so a caster that nobody sees may be coarse.
- Blending depends on the view. A caster in two cascades can differ by up to the threshold in texels, so cascades should overlap a little.

## Formats that differ from the architecture document

- Clusters have up to 128 triangles, because `engine/clusters` packs that many. A draw has 384 vertices per cluster.
- An empty pixel of the visibility buffer is 0, and a pixel holds `(entry + 1) * 128 + triangle`. SDL clears a whole-number target to a float on Direct3D 12 and to raw bits on Vulkan, and only 0 is the same in both.
- SDL does not sample whole-number textures. `ids` and `key` are storage textures that a compute shader binds for reading and writing.
- Depth is `near / distance` without a far plane, as in `clusters.DepthPyramid`.
- The depth pyramid is a buffer. SDL cannot read one mip of a texture while it writes the next.
- An instance has 192 bytes, with rotation, scale and stretch apart. `geometry.blood` has the table.

## Why there is no software rasterizer

Compute shaders can draw small triangles faster than the card does, given 64-bit atomics. SDL offers 32-bit ones, so every triangle is drawn twice. On an RTX 3090 at 2560 by 1440 that took 0.51 to 0.63 ms where the card took 0.39 to 0.53 ms, and it left out the large triangles and the pass that joins both pictures. With 12 million triangles in view it would win. No frame draws that many, because hidden ones are culled. `vgeo_check software` repeats the measurement.

## Limits

- Transparent materials do not go through this package.
- A mesh has at most 254 joints, and a vertex four. A mesh that bends gets one detail for all of it, by the distance to the ball around it.
- One mesh with joints in a scene makes all of it use the shaders that can bend. They take about 0.1 ms longer at 2560 by 1440.
- With one sample per pixel an outline that moves by a hundredth of a pixel can turn a pixel over. Antialiasing over time is the renderer's part.
