# Drawing a tile map

In a game's `draw` hook, call `map.draw(mut cx.scene, cx.time.now)`. That is the drawing API for a map; there is no second store-specific path. A game with several map entities reads its maps and calls it with each entity's `Transform2`:

```blood
map.draw(mut cx.scene, cx.time.now, place: at, scale: math.Vec2.splat(2.0))
```

The set's `image`, `columns`, and `rows` describe its atlas. Zero rows means enough rows for the declared tiles. The host takes the actual pixel dimensions from the image when it arrives; no game-side image store or pixel constant is needed. Each tile fills the grid's cell-sized box. Isometric and hexagonal art has transparent corners inside that box. Tile animation chooses the atlas picture, and all eight cell flips/quarter-turn orientations work in rectangular cells too. Placement scales in the map's axes, then rotates, then translates.

Layers are drawn in their array order unless `Layer.order` supplies an explicit drawing layer. `TileStyle.layer` adds to that order. Visibility, opacity, offset and parallax come from the layer. Offsets are in map units; parallax is relative to `scene.camera` and the map origin. It has one placement across split views, and every view contributes to culling.

A layer's `casts` defaults false. `Tile.casts` can override it, including false for an open door in a standing layer. Solidity and casting are separate: collision alone does not turn a floor into a light-blocking wall. The Tiled reader carries bool `casts` and integer `order` properties into those fields.

The map queries its hashed chunk index at the camera bounds. When the view covers more chunk coordinates than the layer stores, it visits the stored chunks instead. Coordinate counts use 64 bits, so even an almost-zero zoom is bounded by the stored chunk count. Transformed tile boxes are tested against every camera on four separating axes. Several distant views query separate regions, with duplicate chunks removed. In the dark, nearby offscreen casting tiles remain so their shadows can enter the view; offscreen floor is omitted. Drawing order is stable across chunk insertion order.

Sheet cells remain typed `Look2.Sheet` entries until the loaded image sizes are known. `Scene.sheet` keeps their metadata in a separate scene table. An owned scene resolves them in place with `Scene.resolve_sheets`, without allocating. Hosts with a borrowed scene use `Scene.resolved_flat`, which copies the flat rendering data without copying 3D models, lights, joints or particles. The inspector can read a cell's world size before its image arrives. Ordinary sprite records carry no sheet payload, and a scene without cells takes an empty-table branch instead of a per-draw scan.

## Measurement

`blood bench engine/worlds/draw_bench.blood -k bench_tiles --samples 9 --warmup-ms 100 --min-ms 30` on Windows, native `-O3`, shared workstation, at `b9eebe083adbd2e1e13ad8fc2a5ff55246ea67190366ece99966c7fe02f8a391` (before the overview review correction). Map construction is outside the measurement. Each iteration creates fresh frame buffers and draws a 32 by 18 metre view at 1920 by 1080 pixels. Both maps must emit exactly 576 cells before timing starts. Each result is the median of nine samples, each at least 30 ms after 100 ms of warmup; large map was measured before small map.

| Map | Stored cells | Median per frame | p95 | Peak RSS |
|---|---:|---:|---:|---:|
| 64 by 64 | 4,096 | 0.0695 ms | 0.0881 ms | 4.1 MiB |
| 2000 by 2000 | 4,000,000 | 0.0614 ms | 0.0666 ms | 21.7 MiB |

These first measurements cover scene construction alone. The total a host pays includes atlas resolution. `blood bench engine/worlds/draw_bench.blood -k bench_tiles_total --samples 21 --warmup-ms 300 --min-ms 100` measures both at `c32608e4ac39785a9dcab6bded86176e88df9209618fde6a7d2732ce44143de5` (the final implementation before this documentation update), with fresh frame buffers and the same view. The second case transfers 20,000 existing 3D draws into and out of each frame; creating them is outside the measurement. The host resolves a borrowed flat subset. The 2D case runs first. Each result has 21 samples of at least 100 ms, after 300 ms of warmup. No other checks from this worker ran during the measurement.

| Draw plus atlas resolution | Median per frame | p95 | Peak RSS |
|---|---:|---:|---:|
| 576 cells | 0.0648 ms | 0.0834 ms | 4.7 MiB |
| 576 cells alongside 20,000 3D draws | 0.0842 ms | 0.1205 ms | 8.3 MiB |

These are CPU measurements, excluding GPU drawing and asset loading. The total medians differ by 0.0194 ms. This includes transferring the existing 3D arrays; resolution reads their presence flag and never copies their elements. The shared workstation has large timing variation: a shorter nine-sample run on the same implementation measured 0.0605 and 0.1550 ms, and the preceding revision measured 0.2687 and 0.2729 ms with a 2.7003 ms p95 outlier. These runs do not establish a precise 3D overhead. The earlier whole-scene clone took 0.7613 ms with the 3D draws (0.8198 ms p95), using reused frame buffers. That older loop differs, so it is evidence of the clone cost rather than a controlled speedup ratio. A preliminary Linux measurement also used reused frame buffers and an earlier representation and is not compared with these results.

Known-answer tests cover grid centres, atlas rectangles, placement and scale, all eight orientations, animation, layer settings, negative chunks, disjoint cameras, shadow casters outside the view, CPU pixels, native quad/surface data and inspector picking sizes. An overview at zoom 0.00001 emits all 4,096 cells of a 64 by 64 map in four chunk visits; overflowed float extents are covered on every grid too. Owned resolution has a zero-allocation budget, and a CPU picture test preserves the original 3D geometry. Each behaviour has a planted-fault run. Night Watch now uses the one-line call; its native doorway picture matches the old manual-loop PNG byte for byte. Its CPU picture also draws the map; `sack shot` explicitly leaves the diffuse bounce out.
