# Walking through a large tile world

`TileMap` keeps the cells you put in it. `TileStream` keeps nearby pages of a finite square world and reads others as the cameras move. Its default 64 MiB allowance covers source metadata, resident cells, pending reads and checkpoint copies. Atlas images and picture targets belong to the renderer's separate budget. A game without a stream takes the ordinary map path.

Start with `sack new mine`, enter `mine`, and run `sack add worlds`. Replace `game/game.blood` with the program below, changing `namespace guide.mine` to `namespace mine`. Add the `main` below it. Make a tiny two-colour atlas in the asset folder:

```sh
python -c "import base64,pathlib; pathlib.Path('assets/tiles.png').write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAIAAAABCAYAAAD0In+KAAAAEUlEQVR4nGNQswz4f2l2yH8AEGMEb42hUOsAAAAASUVORK5CYII='))"
```

<!-- program: tile_stream -->
```blood
namespace guide.mine

/// The offline maker asks for one 32-cell chunk at a time, using global chunk coordinates.
pub fn source() -> worlds.TileMaker {
    let set = worlds.TileSet { name: "mine", image: "tiles.png", columns: 2,
        tiles: [worlds.Tile { name: "floor" }, worlds.Tile { name: "ore" }] }
    worlds.TileMaker { plan: worlds.TileBuild { map: worlds.TileMap.new(worlds.Grid.square(1.0), set),
        bounds: (-8192, -8192, 8191, 8191) }, make: chunk }
}
fn chunk(_plan: worlds.TileBuild, _layer: u64, key: sack.TileChunkKey) -> worlds.Chunk {
    worlds.Chunk.make(key) { x, y => worlds.Cell.of(if (key.x * 32 + x ^ key.y * 32 + y) & 7 == 0 { 1u32 } else { 0 }) }
}

@derive(sack.World)
pub struct Walk {
    pub ids: sack.Entities = sack.Entities.new()
    pub map: worlds.TileStream = worlds.TileStream.open("mine/mine.tile-index")
    pub at: math.Vec2 = math.Vec2.ZERO
}
impl sack.Game for Walk {
    fn start(mut cx: sack.Ctx) -> Walk { cx.camera.fit(math.Vec2.new(24.0, 13.5)); Walk {} }
    fn update(mut w: Walk, mut cx: sack.Ctx) {
        w.at = w.at.add(cx.input.move_dir().scale(12.0 * cx.time.dt))
        cx.camera.target = w.at
    }
    fn late_update(mut w: Walk, mut cx: sack.Ctx) { w.map.follow(mut cx) }
    fn draw(w: Walk, mut cx: sack.Ctx) { cx.scene.pixel_art = true; w.map.draw(mut cx) }
}

test "the maker supplies exactly one chunk and an unopened stream names unread cells" {
    let maker = source(); let make = maker.make
    let c = make(maker.plan, 0, sack.TileChunkKey { x: -1 })
    assert c.get(0, 0) == worlds.Cell.of(1)
    let s = worlds.TileStream.open("mine/mine.tile-index")
    assert s.get(0, 0, 0) == .Waiting && s.loaded() == 0 && s.memory().total <= s.limit()
}
```

<!-- window: tile_stream -->
```blood
pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native } { platform.play<Walk>("A large mine", platform.DesktopOptions {}) }
}
```

Now make the pages once and start walking with WASD or the arrow keys:

```sh
sack tiles --function mine.source --out assets/mine
sack run
```

This example has 268,435,456 cells, over one hundred times even the maximum resident cell capacity. The maker writes about 1.1 GB of pages to disk; generation takes time and does not build a complete map in memory. It retains a bounded window of chunks, checks their halos, and publishes `mine.tile-index` last. Running the maker again keeps old immutable pages, so an older recording or checkpoint can still name them. Keep those files when distributing the game.

The one drawing difference from `TileMap` is the context: write `map.draw(mut cx)` for a stream. An ordinary map still uses `map.draw(mut cx.scene, cx.time.now)`. Call `follow` once per picture after setting every camera, either at the end of `update` or in `late_update` after camera or film work. It follows all split views too. Pass the same optional `TileStyle` to follow and draw. A missing or misordered call gives both a visible line and a `cx.problems` entry saying what to write. A pending page shows Loading tiles; it never becomes a known empty cell. `get` distinguishes `Ready`, `Waiting`, `Outside` and `Failed`.

For a map already written as a level's `TilePlan`, name that placement and the pure function returning its tile set:

```sh
sack tiles --level assets/mine.level --entity room.floor --set mine.tiles --out assets/mine
```

The default field is `plan`; use `--field another_name` when needed. Prefabs and overrides are expanded without starting the game. Unicode signs and automatic tiles keep the ordinary map's coordinates and paint order. Shared automatic-ground memberships need a pure chunk function instead. `sack check` and `sack bake` validate tile sources a page at a time. Version one accepts square grids, up to 16 layers and 21,845 layer pages; an unsupported source says how to change it.

This delivery reads and draws. Keep an ordinary `TileMap` for collision or live editing until the streaming collision and saving deliveries arrive. A stream is an opt-in resource, as above, or a component in an author-owned `Store<TileStream>`; `worlds.Part.tile_map` continues to hold ordinary maps.

[Back to levels and tile rooms](levels.md), or [the first hour](../guide.md).
