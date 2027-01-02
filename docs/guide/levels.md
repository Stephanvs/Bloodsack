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

## What next

For a tile world larger than memory, continue with [Walking through a large tile world](tile-streams.md).

[Back to the first hour](../guide.md), or continue with [Ground, islands and large terrain](terrain.md).
