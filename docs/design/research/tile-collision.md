# Tile collision follows changed chunks

In `fixed_update`, before `phys2.step`, a game calls:

```blood
w.phys.stand_on_tiles(mut w.worlds.tile_map, w.transform, layer: 0)
```

No Body, Chain or `harden` system is needed for those maps. Hopper keeps its
separate camera-bounds helper. An author who supplies a Chain for the same map
keeps that chain and its existing behavior.

The physics part owns fixed bodies for the 32-cell chunks of the chosen layer.
Only changed geometry rebuilds. Content marks include the cell size, grid,
solid shapes and one-way flags, plus the one-cell strips and corners of adjacent
chunks. An interior edit does not invalidate another chunk. Changing the set's
image, animation or tile names does not rebuild collision. Choosing a different
tile number for a cell still changes its content mark, even when both tiles have
the same solid form. Replacing a component with
different geometry changes its marks too.

Each chunk supplies only its own exposed boundary. Real adjacent cells remove
internal sides; ghost vertices come from the neighbouring boundary across a
chunk end. Straight runs merge within a chunk, so a long flat floor does not
need a collider for every cell. Holes, slopes, mirrored shapes and the other grid
forms keep the geometry of `TileMap.outlines`. `Tile.one_way` defaults to false;
true lets a mover drop through the boundary of that tile.

Removed maps, transforms and chunks remove their cached collision. The old
entity remains available for ended-contact ownership. A rebuild wakes what the
old chunk held; raised support lifts a rider once, including a crate spanning
two chunks. The cache and its physics shapes are part of the saved physics part.
Tile maps also save their geometry marks. These are additions to their saved
shapes, not a promise to restore earlier engine snapshots.

## The source boundary

`sack.TileGround` separates storage from physics. Ordinary maps supply cheap
chunk marks and `Ready` edges. `TileChunkRead` also has `Waiting`, `Outside` and
`Failed`: unread data never becomes an empty chunk. Optional `tile_info` gives
cell size, layer offset and bounds, last-follow frame, available room and a
source-declared collision reservation per chunk. `commit_tiles` runs before
marks are read; `pin_tiles` reserves pins and bytes before geometry is built.
The defaults do nothing for an ordinary map.

Stream admission and contact/joint group holding remain slice 10's next part.
Until then an unread or failed chunk, or a refused pin reservation, retains old
collision, names the reason, and conservatively holds `Part.step` as a whole.
This delivery implements the complete ordinary-map path, not streamed movement.

## Checks and CPU cost

Blood 0.0.30 was used with retained build data. The physics package passes 260
tests, worlds passes 126, and Hopper's main gameplay file passes 14. One added
seam-contact test also passes, checking that the forces beside a flat chunk
join never push a round body sideways. Separate
focused cases cover real map seams, a door crossing a chunk border without a
world step, 1,000 actual cell changes, sleeping support, bounded body reuse,
one-way drop, authored chains, snapshot restore and recorded gameplay changes.

`python tools/core/design_tile_mutations.py` deliberately disables revision
rebuilds, replaces real ghost neighbours with open ends, and disables rider
lifting, one at a time. All three are caught by their intended assertions;
production source is restored byte for byte after every case. The first
frictionless rolling-ball witness alone did not catch removed ghosts, which
is why the independent contact-direction check was added.

`blood run --release tile_collision_cost.main` measures an eight-chunk,
256-cell floor, after 100 warmup calls. Each of five samples measures 5,000
unchanged calls, then 100 calls with one changed interior cell. The cost of the
cell edit is included. This is a CPU measurement on a shared workstation, not a
frame-rate or human-timing claim.

| Microseconds per call | Median | Sample range |
|---|---:|---:|
| Unchanged | 0.607 | 0.570 to 0.662 |
| One changed cell | 65.966 | 60.838 to 87.678 |

All 25,000 measured unchanged calls allocate zero times. The five individual
samples and method are in [the measurement file](tile-collision-cost.json).
No graphics, desktop input or speaker audio is used. Full verification remains
pending CI.
