# Walking through a large tile world

`TileMap` keeps the cells you put in it. `TileStream` keeps nearby pages of a finite square world and reads others as the cameras move. Its default 64 MiB allowance covers source metadata, resident cells, pending reads, collision reservations and checkpoint copies. Atlas images and picture targets belong to the renderer's separate budget. A game without a stream takes the ordinary map path.

Start with `sack new mine`, enter `mine`, and run `sack add worlds`. Replace `game/game.blood` with the program below, changing `namespace guide.mine` to `namespace mine`. The test at the end replaces the starter test in `game/game_tests.blood`; keep `namespace mine` at the top of both files. Add the `main` below the game. Make a tiny two-colour atlas in the asset folder:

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
        bounds: (-2048, -2048, 2047, 2047) }, make: chunk }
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

This example has 16,777,216 cells and writes about 70 MB of pages to disk. It keeps only nearby pages in the 64 MiB source allowance; generation does not build a complete map in memory. Change the bounds to `(-8192, -8192, 8191, 8191)` for sixteen times the cells and about 1.1 GB on disk with this pattern. Empty cores need no page file. A uniform page uses 68 bytes, or 2,132 bytes when its exact neighbour halo differs; other pages use 67,664 bytes. It retains a bounded window of chunks, checks their halos, and publishes `mine.tile-index` last. Running the maker again keeps old immutable pages, so an older recording or checkpoint can still name them. Keep those files when distributing the game.

The one drawing difference from `TileMap` is the context: write `map.draw(mut cx)` for a stream. An ordinary map still uses `map.draw(mut cx.scene, cx.time.now)`. Call `follow` once per picture after setting every camera, either at the end of `update` or in `late_update` after camera or film work. It follows all split views too. Pass the same optional `TileStyle` to follow and draw. A missing or misordered call gives both a visible line and a `cx.problems` entry saying what to write. A pending visible page shows Loading tiles; it never becomes a known empty cell. At most four page reads are in flight, and `follow` adopts at most one reply per picture. Moving faster than reading and validating can bring that line back; pending prefetch alone does not. `get` distinguishes `Ready`, `Waiting`, `Outside` and `Failed`.

For a map already written as a level's `TilePlan`, name that placement and the pure function returning its tile set:

```sh
sack tiles --level assets/mine.level --entity room.floor --set mine.tiles --out assets/mine
```

The default field is `plan`; use `--field another_name` when needed. Prefabs and overrides are expanded without starting the game. Unicode signs and automatic tiles keep the ordinary map's coordinates and paint order. Shared automatic-ground memberships need a pure chunk function instead. `sack check` and `sack bake` validate tile sources a page at a time. Version one accepts square grids, up to 16 layers and 21,845 layer pages; an unsupported source says how to change it.

For collision, put the stream in a store beside its transform and use the same call as for an ordinary map. The map entity needs no Body or Chain:

<!-- program: tile_stream_floor -->
```blood
namespace guide.mine_floor

@derive(sack.Entity)
pub struct Mine {
    pub map: worlds.TileStream
    pub transform: sack.Transform2 = sack.Transform2 {}
}

@derive(sack.Entity)
pub struct Miner {
    pub transform: sack.Transform2
    pub mover: phys2.Mover = phys2.Mover.of(phys2.Shape.capsule(height: 0.9, radius: 0.35))
}

@derive(sack.World)
pub struct Dig {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub maps: sack.Store<worlds.TileStream> = sack.Store.new()
    pub phys: phys2.Part = phys2.Part {}
    pub new_mines: sack.Spawns<Mine> = sack.Spawns.new()
    pub new_miners: sack.Spawns<Miner> = sack.Spawns.new()
}

impl sack.Game for Dig {
    fn start(mut cx: sack.Ctx) -> Dig {
        cx.camera.fit(math.Vec2.new(24.0, 13.5))
        let w = Dig {}
        w.new_mines.add(Mine { map: worlds.TileStream.open("mine/mine.tile-index") })
        w.new_miners.add(Miner { transform: sack.Transform2.at(math.Vec2.new(2.0, 3.0)) })
        w
    }
    fn fixed_update(mut w: Dig, mut cx: sack.Ctx) {
        sack.each(mut w.phys.mover) { _, mut m =>
            m.velocity.x = 6.0 * cx.input.move_side()
            m.velocity.y = if m.grounded { 0.0 } else { m.velocity.y - 28.0 * cx.time.dt }
        }
        // After adding bodies or changing their places, and before the step.
        w.phys.stand_on_tiles(mut w.maps, w.transform)
        phys2.step(mut w.phys, mut w.transform, mut cx)
    }
    fn late_update(mut w: Dig, mut cx: sack.Ctx) {
        // Once for each picture, after every camera has its place.
        sack.each(mut w.maps) { _, mut map => map.follow(mut cx) }
    }
    fn draw(w: Dig, mut cx: sack.Ctx) { if w.maps.one() is .Some(map) { map.draw(mut cx) } }
}

test "without its ground the miner waits in the air, and the game says what is missing" {
    let t = sack.headless<Dig>()
    t.step(120)
    assert t.world.transform.get(t.world.phys.mover.first() ?? worlds.nobody()) is .Some(p) && p.pos.y == 3.0
    assert t.problem_text().contains("mine.tile-index")
}
```

A streamed layer uses its source cell size, layer offset and map entity's `Transform2`. Collision needs parallax `[1, 1]` and scale `[1, 1]`. Use the map entity's `Transform2` as `TileStyle.place` for follow and draw; the defaults match at the origin. A mismatched placement or invalid layer is named. With a custom physics duration, pass the same `seconds` to `stand_on_tiles(..., seconds: seconds)` and `phys2.step_for`. Refresh every collision layer before every step. An ordinary `TileMap` keeps its existing path and call.

Every enabled body, including a sleeper or a body added directly to `Space`, pins its swept neighbourhood. Movers pin the ground they can cross too. A missing page holds the whole contact or joint group, keeping its old collision, pose, velocity, sleep and joints. Other groups keep moving. Waiting steps discard force and impulse commands rather than collecting a burst for later. The held-body count appears in the scene's problems after half a second of the same continuous wait. A failed page, refused reservation, missed follow or collision refresh reports immediately and says which line to write. A returned unchanged page reuses its collision and leaves sleepers asleep. A teleport requested while held is applied once its destination is ready. Raising or moving support can hold a rider for one extra selection before applying its lift.

The 64 MiB source allowance also reserves conservative collision geometry, builder work and two checkpoint copies. The union of camera and collision pins has at most 64 pages and 1,024 collision chunks across the source's layers. A union or geometry reservation that cannot fit is refused before building it; existing collision stays and affected groups wait. Unselected ready cache pages may be evicted to make room; selected pages and unacknowledged reads keep their ownership. Raise `TileStreamOptions.limit` or reduce separated enabled bodies if needed. The source retains its collision high-water reservation, including reusable solver buffers, while it lives; an absent page never drops its old geometry allowance. Live editing and persistent tile overlays remain a later delivery; `worlds.Part.tile_map` continues to hold ordinary maps.

The [real-file delivery readings](../design/research/tile-guide-delivery.md) record the maker, disk allocation, native and browser walks at 12 and 100 m/s, and the limits of those measurements.

[Back to levels and tile rooms](levels.md), or [the first hour](../guide.md).
