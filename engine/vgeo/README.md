# vgeo

Virtualized geometry on the GPU. A scene can hold hundreds of millions of triangles. Each frame draws about one per pixel, chosen by how large their error looks. `engine/clusters` prepares the meshes and is the CPU reference for every decision.

## Draw a mesh

```blood
let g = vgeo.Renderer.open(mut gpu, width: 2560, height: 1440)?
let rock = g.scene.add(clusters.pack(clusters.build(clusters.prepare(mesh))?)?)?
let one = g.scene.place(rock, clusters.Placement { pos: math.Vec3.new(0.0, 0.0, -5.0) })?

// Each frame:
g.scene.move_to(one, somewhere)?
let c = gpu.commands()?
let drawn = try g.draw(mut gpu, mut c, vgeo.Camera.looking(eye, target, width: 2560.0, height: 1440.0))
c.submit()?
```

- `g.surface` then holds colour, normal, roughness, emission, motion and a stable key for every pixel. A lighting pass reads these and no geometry.
- A scene that fits in `Options.pool_bytes` loads by itself. A larger one streams, and coarser clusters fill in meanwhile.
- `Lens.threshold` is the largest error in pixels. 1.0 is the default. 0.5 draws more triangles and pops less.
- `Renderer.draw_shadow` draws the scene for a sun or for any other camera with a forward depth.
- `Follower.sync` keeps a scene equal to the `clusters.Shown` components of a world.
- `Renderer.paint` colours clusters, levels, triangles or copies. `Renderer.choose_for` holds the choice still while the camera flies on.

## What a frame does

1. `begin` puts the camera into the space of every copy. All later decisions read these numbers, so clusters of a group always agree.
2. `select` walks the search trees and lists the clusters to draw. What the last frame's depth pyramid hides waits for the late half.
3. `draw` draws the list with one indirect call. The vertex shader reads the packed pages.
4. `build_pyramid` keeps the farthest depth of every square of the picture.
5. `select` and `draw` run again for what waited. Then the pyramid is built for the next frame.
6. `resolve` rebuilds the surface from the visibility buffer.

Each is a plain function over the device, the commands and named buffers. `Renderer.draw` shows the order.

## Promises, and the tests behind them

| Promise | Test |
|---|---|
| The GPU chooses exactly the clusters of the CPU reference | `select_tests.blood`, on both backends |
| Occlusion culling changes no depth bit, also after jumps and with moving things | `select_tests.blood` |
| The surface equals ordinary drawing | `surface_tests.blood` |
| A full list or a missing page gives coarser geometry and no hole | `select_tests.blood` |

The tests are in `examples/vgeo_check`. Its program flies through a canyon of 842 million triangles and measures time and quality.

## Formats that differ from the architecture document

- Clusters have up to 128 triangles, because `engine/clusters` packs that many. A draw has 384 vertices per cluster.
- An empty pixel of the visibility buffer is 0, and a pixel holds `(entry + 1) * 128 + triangle`. SDL clears a whole-number target to a float on Direct3D 12 and to raw bits on Vulkan, and only 0 is the same in both.
- SDL does not sample whole-number textures. `ids` and `key` are storage textures that a compute shader binds for reading and writing.
- Depth is `near / distance` without a far plane, as in `clusters.DepthPyramid`.
- The depth pyramid is a buffer. SDL cannot read one mip of a texture while it writes the next.
- An instance has 160 bytes, with rotation and scale apart. `geometry.blood` has the table.

## Why there is no software rasterizer

Compute shaders can draw small triangles faster than the card does, given 64-bit atomics. SDL offers 32-bit ones, so every triangle is drawn twice. On an RTX 3090 at 2560 by 1440 that took 0.51 to 0.63 ms where the card took 0.39 to 0.53 ms, and it left out the large triangles and the pass that joins both pictures. With 12 million triangles in view it would win. No frame draws that many, because hidden ones are culled. `vgeo_check software` repeats the measurement.

## Limits

- Copies have one scale for all axes. Skinned meshes, cut-out materials and transparent ones do not go through this package.
- All materials share one set of texture arrays. There is no bin per material.
- The error of a cluster covers positions and not normals, so shading can change a little when the detail does.
- `read_requests` waits for the GPU, because the platform cannot read a buffer back later.
