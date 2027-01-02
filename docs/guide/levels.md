# Levels and tile rooms

## 12. A level from a file

Blood has no `include`. Texts and data lie in the folder `assets`, a constant names them, and `cx.files.read` brings them. For a level `worlds.open_file` does that, and puts everything into the world that the level names. `sack add worlds` and `sack add phys2` bring the two packages.

<!-- program: level -->
```blood
namespace guide.level

const LEVEL: sack.Asset = sack.Asset { path: "first.level" }

/// A level places these two by name. `at` in the level is the place in `transform`.
@derive(sack.Entity)
pub struct Hero {
    pub transform: sack.Transform2
    pub mover: phys2.Mover = phys2.Mover.of(phys2.Shape.capsule(height: 0.9, radius: 0.35))
}

@derive(sack.Entity)
pub struct Rock {
    pub plan: worlds.TilePlan
    pub transform: sack.Transform2 = sack.Transform2 {}
}

@derive(sack.World, worlds.Levels)
pub struct Hop {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub phys: phys2.Part = phys2.Part {}
    pub worlds: worlds.Part = worlds.Part {}
    pub new_heroes: sack.Spawns<Hero> = sack.Spawns.new()
    pub new_rocks: sack.Spawns<Rock> = sack.Spawns.new()
}

/// The tiles that the level can name.
fn cave() -> worlds.TileSet { worlds.TileSet { name: "cave", tiles: [worlds.Tile { name: "stone", solid: .Full }] } }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Hop, mut cx: sack.Ctx) }

@derive(System)
fn walk(mut mover: sack.Store<phys2.Mover>, input: sack.Input, time: sack.Time) {
    sack.each(mut mover) { _, mut m =>
        m.velocity.x = 6.0 * input.move_side()
        m.velocity.y = if m.grounded { 0.0 } else { m.velocity.y - 28.0 * time.dt }
    }
}

impl sack.Game for Hop {
    fn start(mut cx: sack.Ctx) -> Hop {
        let w = Hop {}
        w.worlds.add_set(cave())
        w
    }
    fn fixed_update(mut w: Hop, mut cx: sack.Ctx) {
        w.phys.stand_on_tiles(mut w.worlds.tile_map, w.transform, layer: 0)
        System_for_walk(mut w, mut cx)
        phys2.step(mut w.phys, mut w.transform, mut cx)
    }
    // `fixed_update` stands still behind a loading page, so whatever loads stands here.
    fn update(mut w: Hop, mut cx: sack.Ctx) {
        // It says yes once, when everything is in the world.
        if worlds.open_file(mut w, mut cx, LEVEL) { cx.camera.fit(math.Vec2.new(12.0, 6.0)) }
        worlds.System_for_build(mut w.worlds, mut cx)
    }
}

/// What is in the file. The lower left sign is the metre from 0 to 1, and a space is nothing.
const FIRST: str = """
Rock { plan: { set: "cave", legend: [{ sign: "#", tile: "stone" }], rows: [
    "#          #"
    "#          #"
    "############"
] } }
Hero { at: [2, 1.6] }
"""

test "the hero stands on the rock of the level, and walks to its end" {
    let files: Map<str, Vec<u8>> = Map.new()
    files.insert(LEVEL.path.clone(), std.bytes.of_str(FIRST))
    let t = sack.headless<Hop>(files: files)
    t.hold(.D)
    t.step(180)
    assert t.problem_text() == ""
    assert t.world.phys.mover.one() is .Some(m) && m.grounded
    assert t.world.transform.get(t.world.phys.mover.first() ?? worlds.nobody()) is .Some(p) && p.pos.x > 10.0
}

test "the level has no mistake" { assert worlds.report<Hop>(FIRST, sets: [cave()]) == "" }

test "Hop holds together" { assert sack.try_game<Hop>() == "" }
```

The map needs no Body or Chain. Before `phys2.step`, `stand_on_tiles` follows changed chunks, removes collision for missing maps, and wakes or carries their riders. A game that opens a door or digs tiles makes the same call. Supplying your own Chain keeps that authored collision instead.

A mistake in the file is a line in `cx.problems` with its place, and the level opens as soon as you save the file without it. The loading page of a game from `sack new` waits for the level by itself. The comment of [`engine/worlds`](../../engine/worlds/package.blood) shows a whole level and how it is written, and `worlds.guide<Hop>()` lists what a level of your game can say. [`examples/hopper`](https://github.com/Stephanvs/Bloodsack/tree/main/examples/hopper) is a platformer made this way.

### Painting a tile room while it stands still

Run with `sack run --inspect`, stop, select the thing with a `worlds.TilePlan`, and choose **Paint tiles** in Build level. The palette shows tile or automatic-ground names, colour markers and their legend signs, plus an eraser. Brush, line, rectangle and fill each make one Undo step per drag. RMB picks a tile; Shift-drag draws a straight line. Fill stays inside the existing row bounds and refuses more than 4096 cells. Automatic tiles are painted by their ground name, so their neighbours fit again.

Review changes, then Save level uses the same compare-before-replace guard as placements. Only changed row literals are replaced; unchanged comments, spacing, legend order and other kinds stay. A new tile gets an unused sign and one appended legend entry. Rows can grow right, up and down. The default `TilePlan.bottom: 0` names the y coordinate of the lowest row; downward growth changes it so existing cells stay in place. Painting left of x=0 is refused: add another map or move this map explicitly. One plan is bounded to 2048 rows or columns and 1048576 cells. Inherited prefab rows need explicit rows and legend on the edited instance before they can be saved.

The engine refreshes the map immediately. The cave's `w.phys.stand_on_tiles(mut w.worlds.tile_map, w.transform, layer: 0)` is the line that makes collision follow it during play; the generated inspector calls the same function without running a world step. Its adapter recognises a direct `phys2.Part`, a `worlds.Part` or direct TileMap store, and a direct Transform2 store. A custom arrangement of stores needs its own inspector bridge. Authored Chains keep their authored collision. Custom lights, navigation or other data your game builds from tiles need Go to run that code. Tile edits record source-local cell packets and replay without the inspector or writable files.

### A top-down tile room

A tile map can also be made in code, without physics or a level file. `sack add worlds` brings it. This room uses an atlas of four 16 by 16 pixel pictures in one row: floor, wall, carpet and door. Each cell is one metre. Ground and standing walls have separate layers, so opening the door leaves the floor beneath it.

`TileMap.fill` includes both ends: filling from `(0, 0)` through `(6, 4)` paints 7 by 5 cells.

In `draw`, one line shows the map: `map.draw(mut cx.scene, cx.time.now)`. It loads the atlas through the host, takes tile pixels from the image and the set's columns and rows, selects animation frames, and visits only chunks near the cameras. The grid sets the world size; square, isometric and both hexagonal grids work. `map.draw(mut cx.scene, cx.time.now, place: t, scale: math.Vec2.splat(2.0))` moves, turns and scales the whole map. Cell flips and turns stay inside each cell. `Layer.order` puts layers before or after other sprites; invisible layers are left out. A standing layer sets `casts = true`; a tile's `casts: .Some(false)` can leave a doorway open to light. No layer number is special. In the dark, nearby offscreen standing tiles remain as shadow casters. `sack shot` uses the same atlas rectangles. The test below resolves a known 64 by 16 pixel atlas to inspect them without loading a file. `worlds.build` is needed for `TilePlan` entities, not for maps made directly like this one.

<!-- program: tile_room -->
```blood
namespace guide.tile_room

fn room() -> worlds.TileMap {
    let set = worlds.TileSet { name: "room", image: "room.png", columns: 4, tiles: [
        worlds.Tile { name: "floor" }, worlds.Tile { name: "wall", solid: .Full }
        worlds.Tile { name: "carpet" }, worlds.Tile { name: "door", solid: .Full }
    ] }
    let m = worlds.TileMap.new(worlds.Grid.square(1.0), set)
    let walls = m.add_layer("walls")
    m.layers[walls].casts = true
    m.fill(0, 0, 0, 6, 4, worlds.Cell.of(0))
    m.fill(0, 2, 1, 4, 3, worlds.Cell.of(2))
    m.fill(walls, 3, 0, 3, 4, worlds.Cell.of(1))
    m.set(walls, 3, 2, worlds.Cell.of(3))
    m
}

test "the door opens for walking and light while the carpet stays on the floor" {
    let m = room()
    let door = m.grid.center(3, 2)
    assert m.is_solid(1, door) && !m.is_solid(1, m.grid.center(1, 2))
    let scene = sack.Scene.new()
    m.draw(mut scene, 0.0)
    scene.resolve_sheets([(64, 16)])
    assert scene.draws2.len() == 40
    assert scene.draws2.filter({ d => d.casts }).len() == 5
    assert scene.draws2.any({ d => d.pos == door && d.area.x == 48 && d.casts })
    assert scene.draws2.any({ d => d.pos == door && d.area.x == 32 && !d.casts && d.scale == sack.pixels(16.0) })
    m.set(1, 3, 2, worlds.Cell.EMPTY)
    assert !m.is_solid(1, door)
    scene.draws2.clear()
    m.draw(mut scene, 1.0)
    assert scene.draws2.len() == 39 && scene.draws2.filter({ d => d.casts }).len() == 4
}
```

### A small 2D cave

<!-- find: 2D cave, lamp and darkness, dig a tile, small scaled effect. -->

`sack add worlds fx` brings these two packages. One cell is one metre; this passage fits a small character such as the Hero above. Solid-colour tiles need no atlas. The standing layer casts shadows, low ambient light makes the cave dark, and a lamp follows the place you pass to `picture`. Digging opens one tile and bursts a flat impact effect at one tenth of its authored size. `Transform3.scale` scales the whole effect; `fx.Params.size` changes its particle sizes alone.

<!-- program: cave_2d -->
```blood
namespace guide.cave_2d

fn cave() -> worlds.TileMap {
    let set = worlds.TileSet { name: "cave", tiles: [worlds.Tile { name: "stone", solid: .Full, color: .Some(sack.Color.rgb(0.3, 0.22, 0.15)) }] }
    let map = worlds.TileMap.new(worlds.Grid.square(1.0), set)
    map.layers[0].casts = true
    map.fill(0, 0, 0, 5, 3, worlds.Cell.of(0))
    map.fill(0, 1, 1, 2, 1, worlds.Cell.EMPTY)
    map.erase(0, 4, 1)
    map
}

fn dig(mut map: worlds.TileMap, mut stage: fx.Stage, kind: fx.Kind, at: math.Vec2) {
    let (x, y) = map.grid.cell_at(at)
    map.erase(0, x, y)
    stage.burst(kind, sack.Transform3 { pos: math.Vec3.new(at.x, at.y, 0.0), scale: 0.1 })
}

fn picture(map: worlds.TileMap, stage: fx.Stage, mut cx: sack.Ctx, lamp: math.Vec2) {
    cx.scene.ambient = sack.Color.rgb(0.02, 0.02, 0.03)
    map.draw_boxes(mut cx.scene)
    cx.scene.light2(sack.Light.lamp(800.0), sack.Transform2.at(lamp))
    fx.draw_discs(mut cx, stage)
}

test "digging opens walking and shadows, with a small flat effect in the dark" {
    let map = cave()
    let at = map.grid.center(3, 1)
    assert map.is_solid(0, map.grid.center(0, 0)) && map.is_solid(0, map.grid.center(5, 3))
    assert map.is_solid(0, at)
    let stage = fx.Stage.new()
    let hit = stage.learn(fx.slash_hit())
    dig(mut map, mut stage, hit, at)
    stage.step()
    assert !map.is_solid(0, at)
    let normal = fx.Stage.new()
    let full = normal.learn(fx.slash_hit())
    normal.burst2(full, at)
    normal.step()
    let small = stage.picture()
    let large = normal.picture()
    assert small.cards.len() > 0 && small.cards.len() == large.cards.len()
    assert small.cards[0].size > 0.0 && (small.cards[0].size - large.cards[0].size * 0.1).abs() < 0.0001
    let cx = sack.Ctx {}
    picture(map, stage, mut cx, math.Vec2.new(1.5, 1.5))
    assert cx.scene.ambient.r < 0.1 && cx.scene.lamps2.len() == 1
    assert cx.scene.draws2.any({ d => d.casts })
    for draw in cx.scene.draws2 {
        if draw.casts && draw.look is .Shape(box) { assert !box.touches(sack.Shape2.circle(at, 0.01)) }
    }
}
```

In a game, keep the map and an `fx.Part` in the world. Learn the effect once, call `dig` from `fixed_update`, call `fx.step2` once per fixed step, and call `picture` from `draw`. With tile physics, refresh `w.phys.stand_on_tiles(mut w.worlds.tile_map, w.transform, layer: 0)` after the edit and before `phys2.step`, as in Hop. Fit the camera to the cave in `start`.

## What next

For a tile world larger than memory, continue with [Walking through a large tile world](tile-streams.md).

[Back to the first hour](../guide.md), or continue with [Ground, islands and large terrain](terrain.md).
