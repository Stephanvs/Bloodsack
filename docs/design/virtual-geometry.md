# Very detailed models in a normal frame

A game loads a heavy model in the usual way. `sack bake` and `sack pack` prepare clusters for rigid solid geometry from 250,000 triangles on, and an unbaked model gets them on the loading thread. `platform.Native` supplies the rendering layer. The author writes no cluster setup:

```blood
cx.scene.model(sack.Model { path: "cliff.glb" }, sack.Transform3 {})
```

The full ordinary geometry and all its ordinary levels stay available. Automatic selection counts the triangles that ordinary levels would draw in all views of the window. Above 20 million visible solid triangles it uses clusters; below that it keeps ordinary rendering. Clusters linger for 30 frames after the cost drops. This is a conservative measured threshold, not a prediction for every card or shape. A dense model alone need not select clusters. `Renderer.always_dense` is for comparisons.

Clusters choose detail within an eighth of a pixel of the finished picture. Each near sun map chooses independently within half of its own texel. Far sun maps use ordinary casters and their own level of detail. Rays, path tracing, bounced light and lamp maps see the full model. Glass, cut-outs and parts that bend keep the ordinary path. Two-sided solids keep both sides. A card without enough memory returns every part to ordinary drawing in the frame that fails and reports it through `Renderer.problems`.

`clusters take` brings pages and material tables into the frame while ordinary geometry is usable. `clusters ready` prepares the pipelines and scene-sized work buffers for each view before a later move or crowd first needs them. A scene that has no dense model lists neither pass. Exact runs wait for the preceding page request at a fixed frame boundary; neither gameplay nor fixed updates depend on GPU completion. The background builder asks whether the reader is still open between chunks and simplification jobs, so shutdown does not wait for all remaining cluster levels. An uninterrupted build produces the same packed bytes as the offline builder.

## Cost at 1920 by 1080

The model is the procedural rock of `examples/levels_check`, with 998,000 triangles. Fields use rocks about a metre wide; the closest are about four metres from the eye. The farther fields use the same positions with the eye at 60 metres. Cliffs use rocks 14 metres wide in two rows around the eye. A hundred cliffs have 37.84 million visible ordinary-level triangles; a hundred field rocks have 11.76 million.

The measurements use an RTX 3090 and the explicitly selected native Vulkan backend. One form gets 50 warm frames, then 40 GPU timestamp samples. A reported value is the sum of the lower quartiles for geometry in the picture and the sun maps, in milliseconds. This includes cluster selection, drawing, material resolution and ordinary surface lighting, and excludes the other lighting, tone and sky work. Forms run in order: ordinary levels, forced clusters, automatic, whole. Image error is mean absolute error over RGBA bytes against whole geometry after 16 settled pictures. It is not a per-pixel maximum.

Repeated measurements of the integrated renderer gave the ranges below. The measured commits are `21840551edc22ddc95e703b3fe64fa3d000522c60fcb5fa201c0d61ad10c53d6` and the final implementation `9bccb089eb447c52e6e1f01ab7d0b79ba85c9fd2a4aa5e3d09a2a8bb1cd78269`, on main `dca7e748552f74c4773f8b8bd50091b81ba1c42bce85c5f8b9a499de759ce9ef`. Neither run changes the pixel-error bound of ordinary levels.

| Layout | Automatic choice | Automatic ms | Ordinary levels ms | Whole ms | Automatic mean error, of 255 |
|---|---|---:|---:|---:|---:|
| Field, 24 | ordinary | 1.295-1.298 | 1.389-1.390 | 8.653-8.678 | 0.10970 |
| Field, 100 | ordinary | 2.705-2.716 | 2.692-2.699 | 29.652-29.739 | 0.20682 |
| Farther field, 24 | ordinary | 0.074 | 0.068-0.069 | 3.859-3.877 | 0.00431 |
| Farther field, 100 | ordinary | 0.162 | 0.155-0.156 | 16.004-16.006 | 0.00865 |
| Cliffs, 24 | ordinary | 3.246-3.251 | 3.178-3.201 | 5.075 | 0.00365 |
| Cliffs, 100 | clusters | 4.228-4.233 | 8.178-8.180 | 16.768-16.775 | 0.08291 |

The near field keeps exactly the ordinary-level picture. In the hundred-cliff layout automatic clusters cost about half as much as ordinary levels and a quarter as much as whole geometry. Twenty-four cliffs conservatively keep ordinary levels even though forced clusters were a little faster there. The CPU cost of the automatic hundred-cliff frame was 0.46 ms, compared with about 0.23-0.29 ms for ordinary levels.

## Memory and arrival

Keeping every ordinary level beside clusters costs more than keeping a 250,000-triangle proxy. For the same 998,000-triangle model, CPU-generated upload bytes and reserved model buffers were:

| Ordinary form beside clusters | Geometry and level uploads | Reserved model buffers |
|---|---:|---:|
| Compact proxy | 6,383,848 bytes | 7,855,984 bytes |
| Full model and all levels | 39,987,288 bytes | 56,672,784 bytes |
| Added by retaining the model | 33,603,440 bytes | 48,816,800 bytes |

Reserved model memory counts vertex, joint-weight and index buffers above the built-ins. The cluster pages and work lists are unchanged between these forms, so they cancel in the difference. This stays below 60 MB of extra reserved memory per million triangles. It also makes rays and lamps exact and lets the ordinary path remain the cheaper choice in fields.

`levels_check arrival` prepares and packs the same model outside the frame loop, queues it at frame 30 through `Renderer.bring_model`, and adds a hundred cliffs at frame 120. It submits and waits every frame. Two runs of `21840551edc22ddc95e703b3fe64fa3d000522c60fcb5fa201c0d61ad10c53d6` measured:

- CPU preparation outside frames: 28.27 and 33.17 seconds. Bake during packaging to do this before play.
- Full ordinary geometry ready: eight frames, 17.16 and 57.57 ms after queueing.
- Longest incoming frame: 17.76 and 25.07 ms. Before arrival, the longest warm frame was 11.07 and 10.40 ms.
- Clusters first selected at frame 121: 12.18 and 14.53 ms for that frame, with no first-use buffer or pipeline creation. The later crowd frame maximum was 7.08 and 6.41 ms.
- No renderer problems were reported.

The earlier compact-proxy implementation made ordinary geometry ready in one frame, 2.03-11.67 ms after queueing, with a longest incoming frame of 14.01-36.00 ms. Retaining full geometry trades more upload frames and reserved memory for correct ordinary cost selection and exact secondary geometry. These are warm-driver measurements; they do not promise a cold shader-cache startup time.

## Repeating the measurements

`examples/levels_check` has `matrix` and `arrival` commands. They require the timestamp clock of `vulkan.Backend` and explicitly request `.NativeVulkan`; without that backend they report the missing backend instead of measuring SDL by mistake. Add `engine/vulkan` and provide `vulkan.Backend` after the platform in a source copy, as `engine/vulkan/everywhere.py` does. Build `levels_check.main` for release and run `matrix` or `arrival` from that copy's root. The image tests themselves cover Direct3D 12 and SDL Vulkan; an explicit native Vulkan copy covers the native driver too.

Ordinary games were also compared before and after cluster support. Ten alternating desktop starts had identical pixels, passes and 70,638,256 frame GPU bytes. Median first-frame time was 37.44/38.20 ms, within the variation. The executable grew by 446,976 bytes. The desktop baseline comparison predates the final rebase. The final Swarm browser A/B against main `dca7e748552f74c4773f8b8bd50091b81ba1c42bce85c5f8b9a499de759ce9ef` has ten reachable shader entries in both builds, identical 2,502,920 startup bytes and an identical 2,461,573-byte WebAssembly file (SHA-256 `a237ee043050d703887d011a461b80ba70ee999cdcc5d14a7a6832ef6689a0a3`). The simulated ordinary-scene regression requires identical GPU calls, upload bytes, argument hash, passes and memory.

## Validation

The affected CPU batch passed 538 tests, the separate lighting and GPU contract batch passed 210, and the final cluster/detail batch passed 65. Windows platform tests passed 148, with six Linux-only cases skipped. `examples/edit_check` is in the CPU batch; the generated inspector copy compiles and its 46 tests pass.

All ten `examples/levels_check` tests pass on Direct3D 12 and SDL Vulkan. Seven cluster comparisons also pass with an explicitly requested and asserted native Vulkan backend. They include four views, mirrored and stretched instances, cut-outs, glass, bending parts, normal maps with and without a tangent basis, bounced light, lamps and path tracing. The absent-basis fixture explicitly removes the tangents inherited from `Model.ball_of`. Its image limit remains 0.1/255. All 32 standalone GPU tests of cluster selection, streaming and overflow also pass on the final sources.

An actual 259,200-triangle source was run through `sack bake` and `sack pack` on Linux. Both baked files contain clusters, every ordinary triangle and the ordinary levels; the packed executable ran two hidden frames. Faults planted in the cost threshold, sun selection, early preparation and cancellation path fail their regressions. Earlier faults in allocation recovery, two-sided geometry, the ordinary-scene guard and bake attachment were caught too. The final seven loading and reader-shutdown tests pass too. Full repository verification remains for CI.
