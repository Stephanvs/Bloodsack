# API of `worlds`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Worlds and levels for 2D and 3D: a text format, tile maps, terrain, generated layouts and streaming. The comment in [`package.blood`](package.blood) says how to begin. These are the 99 types and 246
functions of the package, in the namespace `worlds`.

| File | What it holds |
|---|---|
| `part` | What this package stores in a game's world, and what a game asks of it |
| `authored_terrain` | Ordinary ground keeps authored edits separate from changes made during play |
| `auto` | Automatic tiles: the author paints "wall", and rules about the neighbours choose the piece of wall |
| `bake` | The baked form of a level: one block of bytes that loads without reading text or comparing names |
| `build` | Tile maps and ground as components, described in a level as plain values and built when they arrive |
| `collapse` | Wave function collapse: fills a map so that every two neighbours fit, after rules or after an example |
| `collision` | What is solid in a layer as few shapes: boxes for square grids, and outlines for every grid |
| `draw` | Tile pictures, with their image sizes left to the host and their work bounded by the cameras |
| `draw_boxes` | Solid square cells draw through a marked tile path; ordinary rectangles keep their smooth edges |
| `erosion` | Rain and landslides that wear ground down |
| `grid` | The three grids a tile map can have, and the way between cells and places in the world |
| `ground_budget` | Pure lifetime allowances shared by source admission, drawing and paged collision |
| `ground_edit` | Atomic brush requests |
| `ground_edit_apply` | Builds every replacement against the same old stroke input, then publishes them together |
| `ground_save` | Durable overlays follow in-memory strokes through recorded input |
| `ground_stream` | Read-only ground residency |
| `level` | A level as data: named placements, prefabs, groups and settings, read from text or built by code |
| `levels` | The derive that lets a world take levels |
| `load` | Loading a level into a world, and writing a world as a level |
| `lod` | Levels of detail for ground, without cracks |
| `page_field` | Presentation samples for paged ground |
| `page_lod` | One quadtree across an immutable paged source |
| `painting` | Bounded tile changes use the same path in a stopped inspector and in ordinary recorded input |
| `parse` | The reader of the text format |
| `pass` | One walk over the fields of an entity type, which reads them from text, writes them as text, or does the same with bytes |
| `problem` | What is wrong with a level, where it is, and what to write instead |
| `regions` | Regions of a world: patches of land with borders like those on a map, each with a climate |
| `rooms` | Rooms and corridors: a floor plan where every room can be reached |
| `scatter` | Plants and rocks on the ground, by rules, with even gaps between them |
| `stream` | Streaming: only the part of a level near the viewers is awake, so a world can be larger than a frame allows |
| `terrain` | Ground as a field of heights: changes while the game runs, holes, rays, normals and materials |
| `tile_follow` | The one-call update and draw contract of TileStream, including split and film cameras |
| `tile_format` | Version-one square tile pages |
| `tile_maker` | Bounded offline tiles, from a pure chunk function or the TilePlan already used by levels |
| `tile_pages` | The immutable pages of a square tile source, shared by its offline maker and live reader |
| `tile_residency` | Camera unions and generation-checked page exchange for TileStream |
| `tile_stream` | Bounded, read-only square tile residency |
| `tiled` | Reads maps of the Tiled map editor in its open JSON format (`.tmj` and `.tsj`) |
| `tiles` | Tile sets and tile maps: layers of cells in chunks, animated tiles, and changes while the game runs |
| `unfold` | Unfolds a level: every prefab is replaced by what it holds, every override lands where its path points, and every placement knows its parent and its place |
| `write` | The writer of the text format |

## `part.blood`: What this package stores in a game's world, and what a game asks of it

```blood
/// An entity that a level placed.
@derive(sack.Component)
pub struct Placed {
    /// Its full name: `gate`, or `west.bulb` for the `bulb` in the prefab placement `west`. Often empty.
    pub name: str = ""
    pub tags: Vec<str> = []
    /// Its place in the unfolded level.
    pub spot: u32 = 0
}

/// Everything this module stores. A game puts one in its world: `pub worlds: worlds.Part = worlds.Part {}`.
@derive(sack.Part)
pub struct Part {
    pub placed: sack.Store<Placed> = sack.Store.new()
    /// Tile maps and ground, as a level describes them and as `System_for_build` made them.
    pub tile_plan: sack.Store<TilePlan> = sack.Store.new()
    pub tile_map: sack.Store<TileMap> = sack.Store.new()
    pub ground_plan: sack.Store<GroundPlan> = sack.Store.new()
    pub ground: sack.Store<Terrain> = sack.Store.new()
    pub stage: Stage = Stage {}
}

/// Which level is loaded, who has which name, and what went wrong.
@derive(sack.Saved)
pub struct Stage {
    /// The name of the level that was loaded last.
    pub level: str = ""
    /// The problems of the last `worlds.open`, as text. Empty when it worked.
    pub problem: str = ""
    // private state
}

/// The entity with this name: `w.worlds.find("gate")`.
pub fn Part.find(p: Part, name: str) -> Option<sack.Id>

/// The entities with this tag, in the order they were loaded.
pub fn Part.tagged(p: Part, tag: str) -> Vec<sack.Id>

/// Whether the entity has this tag.
pub fn Part.has_tag(p: Part, e: sack.Id, tag: str) -> bool

/// This module's systems.
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Part, mut cx: sack.Ctx)
}

/// What the last `worlds.open` found wrong, line by line: the place, the mistake and the fix, and under it the
/// line of the file. Empty when it worked.
pub fn Part.problems(p: Part) -> Vec<str>

/// Forgets what the last `worlds.open` found wrong.
pub fn Part.clear_problems(mut p: Part)

/// Shows the problems of the last `worlds.open` on the screen, one line of text each, and passes them on to
/// `cx.problems`. Call it from `draw`: `worlds.System_for_show_problem(w.worlds, mut cx)`.
pub fn show_problem(stage: Stage, mut ui: sack.Ui, mut problems: sack.Problems)
```

## `authored_terrain.blood`: Ordinary ground keeps authored edits separate from changes made during play

```blood
/// One final source-local height, not a brush motion.
@derive(std.Json)
pub struct GroundHeightSample { pub x: u32, pub z: u32, pub height: f32 }

/// Four eight-bit material weights packed in order, with a total of at most 255. Zero chooses automatic material rules.
@derive(std.Json)
pub struct GroundPaintSample { pub x: u32, pub z: u32, pub mix: u32 }

/// An atomic authored edit, sorted by z then x in each list. At most 65,536 samples belong to one gesture.
@derive(std.Json)
pub struct GroundSamplePacket { pub base: u64, pub before: u64, pub steps: u32 = 1, pub heights: Vec<GroundHeightSample> = [], pub paints: Vec<GroundPaintSample> = [] }

/// Compact reviewable rows for the authored overlay. Play's craters, holes and paint are never scanned into this file.
/// Comments and unchanged row bytes from a loaded edits file are retained.
pub fn Terrain.authored_text(t: Terrain) -> str

/// Applies final authored samples. Runtime-changed chunks are refused before any sample changes.
pub fn Terrain.apply_authored(mut t: Terrain, packet: GroundSamplePacket) -> str
```

## `auto.blood`: Automatic tiles: the author paints "wall", and rules about the neighbours choose the piece of wall

```blood
/// Which neighbours belong to the same ground, one bit each, clockwise from the top.
pub const NORTH: u32 = 1
pub const NORTH_EAST: u32 = 2
pub const EAST: u32 = 4
pub const SOUTH_EAST: u32 = 8
pub const SOUTH: u32 = 16
pub const SOUTH_WEST: u32 = 32
pub const WEST: u32 = 64
pub const NORTH_WEST: u32 = 128

/// What a rule wants of one neighbour.
@derive(Copy, Eq, sack.Saved)
pub enum Want { Any, Same, Other }

/// A rule: the tiles to choose from when the neighbours fit. The first rule that fits counts.
@derive(Eq, sack.Saved)
pub struct AutoRule {
    /// In the order of the bits: up, up right, right, and on clockwise.
    pub around: [Want; 8]
    /// One of these tiles, by the place of the cell, so a wall is not the same tile everywhere.
    pub tiles: Vec<u32>
}

/// How an automatic ground chooses its tiles.
@derive(Eq, sack.Saved)
pub enum AutoKind {
    /// 47 tiles, for edges and corners. The tile for a set of neighbours is `blob_index` of their bits.
    Blob
    /// 16 tiles, for edges only. The bits are 1 up, 2 right, 4 down and 8 left.
    Edges
    /// 64 tiles for hexagons, one bit for each neighbour in the order of `Grid.neighbours`.
    HexEdges
    /// Rules of the author's own, the first that fits.
    Rules(Vec<AutoRule>)
}

/// One automatic ground of a tile set.
@derive(Eq, sack.Saved)
pub struct Auto {
    pub name: str
    pub kind: AutoKind
    /// Its first tile, for all kinds but `Rules`. The others follow in order.
    pub first: u32 = 0
    /// Other tiles that count as the same ground, such as a door in a wall.
    pub also: Vec<u32> = []
}

/// A rule from a picture of the nine cells, the top row first: `rule("?#? #x. ?.?", [7])`. `#` is the same
/// ground, `.` is another one, `?` is any, and the middle is the cell itself. `.None` for another picture.
pub fn rule(picture: str, tiles: [u32]) -> Option<AutoRule>

/// The neighbours that matter to a blob tile. A corner shows only when both edges beside it are the same ground.
pub fn blob_mask(around: u32) -> u32

/// Which of the 47 blob tiles fits the neighbours: 0 stands alone, and 46 is surrounded. The order is that of
/// the bits, counted over the masks that `blob_mask` leaves.
pub fn blob_index(around: u32) -> u32

/// The number of the automatic ground with this name.
pub fn TileSet.auto(s: TileSet, name: str) -> Option<u64>

/// Paints one cell with an automatic ground, and fits the cells around it. `ground` is `set.auto("wall")`.
pub fn TileMap.paint(mut m: TileMap, layer: u64, x: i32, y: i32, ground: u64)

/// Empties a cell, and fits the automatic cells around it.
pub fn TileMap.erase(mut m: TileMap, layer: u64, x: i32, y: i32)

/// Chooses the tile of every automatic cell in a box again. Call it after changing many cells with `set`.
pub fn TileMap.fit(mut m: TileMap, layer: u64, x0: i32, y0: i32, x1: i32, y1: i32)
```

## `bake.blood`: The baked form of a level: one block of bytes that loads without reading text or comparing names

```blood
/// A baked level in memory, checked and ready to load. `worlds.stream` reads placements from one too.
@derive(sack.Saved)
pub struct Baked {
    pub name: str = ""
    // private state
}

/// How many entities it makes.
pub fn Baked.len(b: Baked) -> u64

/// Bakes a level for the world `W`.
pub fn bake<W: Levels + sack.World>(level: Level) -> Vec<u8> fails { Bad }

/// Reads the bytes of `bake`. It fails for bytes that are damaged, and for bytes that were baked for other
/// entity types than those of `W`.
pub fn unbake<W: Levels>(bytes: [u8]) -> Baked fails { Bad }

/// Loads a level from the bytes of `bake`. With damaged bytes, nothing is loaded.
pub fn load_baked<W: Levels + sack.World>(mut w: W, bytes: [u8]) fails { Bad }
```

## `build.blood`: Tile maps and ground as components, described in a level as plain values and built when they arrive

```blood
/// What a sign in the rows of a tile map stands for.
@derive(Eq, sack.Dump)
pub struct Sign {
    pub sign: str
    /// The name of a tile of the set, or of an automatic ground.
    pub tile: str
}

/// A tile map as a level describes it.
@derive(sack.Component)
pub struct TilePlan {
    /// The name of a tile set that the game gave to `Part.add_set`.
    pub set: str
    pub grid: GridKind = GridKind.Square
    pub cell: math.Vec2 = math.Vec2.ONE
    pub legend: Vec<Sign> = []
    /// The y coordinate of the lowest row. Changing this when rows grow downward keeps existing cells in place.
    pub bottom: i32 = 0
    /// The top row first. The lower left sign is the cell `(0, bottom)`. A space is an empty cell, and every other sign needs its
    /// entry in `legend`.
    pub rows: Vec<str> = []
}

/// Ground as a level describes it: hills from noise, worn down by rain and slides.
@derive(Copy, sack.Component)
pub struct GroundPlan {
    pub seed: u32 = 1
    /// Cells on a side, raised to a power of two.
    pub size: u32 = 256
    /// Units between two heights.
    pub spacing: f32 = 2.0
    pub height: f32 = 60.0
    /// The width of the largest hills.
    pub wide: f32 = 260.0
    pub ridges: f32 = 0.6
    /// Drops of rain.
    pub rain: u32 = 0
    /// Slopes above this angle slide, in degrees. 0 lets none slide.
    pub slide: f32 = 0.0
}

/// Builds the ground of a plan. The same plan gives the same ground.
pub fn GroundPlan.build(g: GroundPlan) -> Terrain

/// Builds the tile map of a plan. It returns what it could not use: signs without a tile, and tiles that the set
/// does not have.
pub fn TilePlan.build(p: TilePlan, set: TileSet) -> (TileMap, Vec<str>)

/// Gives the game a tile set that levels can name.
pub fn Part.add_set(mut p: Part, move set: TileSet)

/// Builds the tile map or the ground of every entity that has a plan and nothing built yet. A plan that names a
/// set or a tile that is not there is reported in `stage.problem` and in `cx.problems`.
pub fn build(tile_plan: sack.Store<TilePlan>, mut tile_map: sack.Store<TileMap>, ground_plan: sack.Store<GroundPlan>, mut ground: sack.Store<Terrain>, mut stage: Stage, mut problems: sack.Problems)
```

## `collapse.blood`: Wave function collapse: fills a map so that every two neighbours fit, after rules or after an example

```blood
/// Which tiles may lie beside which.
pub struct Fits {
    /// The cells that can stand in the result.
    pub cells: Vec<Cell> = []
    /// How often each is wanted, next to the others.
    pub weights: Vec<f32> = []
    // private state
}

/// No tiles yet. Add some, then say what fits.
pub fn Fits.new(cells: [Cell]) -> Fits

/// Lets `b` lie to the right of `a`. Both are places in `cells`.
pub fn Fits.allow_right(mut f: Fits, a: u64, b: u64)

/// Lets `b` lie above `a`.
pub fn Fits.allow_above(mut f: Fits, a: u64, b: u64)

/// Learns from an example. It cuts the layer into squares of `size` by `size` cells that overlap, and two
/// squares fit when they agree where they overlap. So every two neighbours of a result are neighbours in the
/// example, and shapes up to `size` cells carry over. Size 1 looks at pairs only, 2 keeps lines and corners,
/// and 3 keeps small rooms. A square is wanted as often as it is there. Squares with an empty cell teach nothing.
///
/// With `mirrored`, the example counts mirrored left to right too. That teaches more from a small example, and suits
/// tiles that look the same both ways, such as grass.
pub fn learn(m: TileMap, layer: u64, size: u32 = 2, mirrored: bool = false) -> Fits

/// How to fill.
pub struct Filling {
    pub seed: u64 = 1
    pub width: u32 = 32
    pub height: u32 = 32
    /// The right edge fits the left one, and the top fits the bottom, so the result repeats without a seam.
    pub wraps: bool = false
    /// Cells that are given: `(x, y, cell)`.
    pub given: Vec<(u32, u32, Cell)> = []
    /// How often to start again when a cell has nothing left to be.
    pub tries: u32 = 30
}

/// A result, row by row from the bottom.
pub struct Filled {
    pub width: u32
    pub height: u32
    pub cells: Vec<Cell>
    /// How many tries it took.
    pub tries: u32
}

/// Why nothing came out.
@derive(Copy, Eq, Show)
pub enum NoFill {
    /// There are no tiles, or the map has no cells or more than a million.
    Nothing
    /// The given cells, or the rules, leave a cell without a tile from the start.
    Impossible
    /// Every try ended in a cell with nothing left. More tries or more pairs that fit help.
    Stuck { tries: u32 }
}

/// The whole message.
pub fn NoFill.text(e: NoFill) -> str

/// Fills a map. Any two neighbours of the result are a pair that `f` allows.
pub fn fill(f: Fits, how: Filling) -> Filled fails { NoFill }

/// Draws a result into a layer, with its lower left cell at `(x, y)`.
pub fn Filled.draw(r: Filled, mut m: TileMap, layer: u64, x: i32, y: i32)
```

## `collision.blood`: What is solid in a layer as few shapes: boxes for square grids, and outlines for every grid

```blood
/// A box along the axes, in the world.
@derive(Copy, Eq)
pub struct Box2 { pub min: math.Vec2, pub max: math.Vec2 }

/// The full cells of a square grid as boxes that do not overlap and cover exactly those cells. Many cells
/// become few boxes. Tiles with a shape of their own are in `TileMap.shapes`. Other grids have no boxes along
/// the axes and return none. Use `outlines` for them.
/// For drawing full cells use `draw_boxes`; these boxes remain geometry for lights, physics and a game's own use.
pub fn TileMap.boxes(m: TileMap, layer: u64) -> Vec<Box2>

/// `boxes` for the cells of one chunk, to build again after `Chunk.version` changed. Use `draw_boxes` for drawing.
pub fn TileMap.chunk_boxes(m: TileMap, layer: u64, chunk_x: i32, chunk_y: i32) -> Vec<Box2>

/// `boxes` for the cells from `(x0, y0)` to `(x1, y1)`, both included.
pub fn TileMap.boxes_in(m: TileMap, layer: u64, x0: i32, y0: i32, x1: i32, y1: i32) -> Vec<Box2>

/// The solid shapes of the tiles that have one of their own, each anticlockwise. They go with `boxes`, for who wants
/// solid pieces and not lines. `outlines` has them already.
pub fn TileMap.shapes(m: TileMap, layer: u64) -> Vec<Vec<math.Vec2>>

/// The lines around everything solid in a layer: full tiles and tiles with a shape of their own, on any grid. Each
/// is closed: its last point joins the first. Cells that touch only at a corner get lines of their own.
///
/// On square and isometric grids tiles that touch become one piece. So the ground goes in one line from a flat
/// floor over a slope and back, and nothing that rolls or runs over it meets a seam.
///
/// The open side is on the left of each line and the solid one on its right, so the top of a floor goes from
/// left to right. That is what a physics engine wants of ground, such as `phys2.Chain.around(map.outlines(0))`.
/// So a line runs clockwise around the outside, and anticlockwise around a hole.
pub fn TileMap.outlines(m: TileMap, layer: u64) -> Vec<Vec<math.Vec2>>
```

## `draw.blood`: Tile pictures, with their image sizes left to the host and their work bounded by the cameras

```blood
/// How a whole map is placed. Scale is applied in the map's axes, then rotation, then translation.
@derive(Copy)
pub struct TileStyle {
    pub place: sack.Transform2 = sack.Transform2 {}
    pub scale: math.Vec2 = math.Vec2.ONE
    /// Added to each layer's order. It lets a map lie behind or before other sprites.
    pub layer: i32 = 0
}

/// Draws the visible cells: `map.draw(mut cx.scene, cx.time.now)`. No pixel size or asset store is needed.
/// Each atlas cell fills `grid.cell`; diamonds and hexagons use transparent art in that box. Tile flips and turns act
/// within the box. A layer's `offset` is in map units; `parallax` follows `scene.camera` relative to the map's origin.
/// All cameras contribute to visibility. In the dark, nearby standing tiles stay too, to cast shadows into the view.
pub fn TileMap.draw(m: TileMap, mut scene: sack.Scene, now: f64, how: TileStyle = TileStyle {})
```

## `draw_boxes.blood`: Solid square cells draw through a marked tile path; ordinary rectangles keep their smooth edges

```blood
/// The solid look of a square tile map. Scale is local, then rotation and translation, as in TileStyle.
@derive(Copy)
pub struct TileBoxStyle {
    pub place: sack.Transform2 = sack.Transform2 {}
    pub scale: math.Vec2 = math.Vec2.ONE
    /// Tints the tile's own colour, or white when it has none.
    pub color: sack.Color = sack.Color.WHITE
    /// Added to the chosen map layer's drawing order.
    pub layer: i32 = 0
    /// Extends full cells at the map's outer bounds by this many local world units.
    pub outside: f32 = 0.0
}

/// Draws full solid square cells, merging a uniform set in each visible chunk. Tile.color is the default look.
/// Axis-aligned shared edges are sharp, like atlas tiles, even when a map moves or its camera scrolls slowly.
/// Ordinary Scene.shape rectangles keep smooth partial-pixel coverage. Shaped tiles are not boxes.
pub fn TileMap.draw_boxes(m: TileMap, mut scene: sack.Scene, layer: u64 = 0, how: TileBoxStyle = TileBoxStyle {})
```

## `erosion.blood`: Rain and landslides that wear ground down

```blood
/// Rain: drops run downhill, take ground where they are fast and drop it where they are slow.
///
/// Each drop follows the method of Hans Theobald Beyer, "Implementation of a method for hydraulic erosion"
/// (2015). What a drop still carries at its end is laid down where it ends, so the ground keeps its mass.
@derive(Copy)
pub struct Rain {
    pub seed: u64 = 1
    /// How many drops fall. About one for each cell gives clear valleys.
    pub drops: u32 = 60000
    /// Cells that a drop runs at most.
    pub steps: u32 = 40
    /// How far a drop keeps its way instead of running straight down, from 0 to 1.
    pub inertia: f32 = 0.05
    /// How much ground water can carry.
    pub capacity: f32 = 5.0
    /// How fast it takes ground, from 0 to 1.
    pub wear: f32 = 0.3
    /// How fast it lays ground down, from 0 to 1.
    pub settle: f32 = 0.3
    /// The part of a drop that dries in one cell.
    pub dry: f32 = 0.015
    /// Cells around a drop that it takes ground from. More gives wider valleys.
    pub radius: u32 = 3
}

/// Lets rain fall on the ground. Returns how much ground moved, as height times cells.
pub fn Terrain.rain(mut t: Terrain, r: Rain = Rain {}) -> f64

/// Lets ground slide where it is steeper than `angle` degrees, `rounds` times. Cliffs become slopes of rubble.
/// Returns how much ground moved, as height times cells.
pub fn Terrain.slide(mut t: Terrain, angle: f32 = 38.0, rounds: u32 = 30) -> f64

/// All ground above height 0, as height times cells. Rain and slides keep it.
pub fn Terrain.mass(t: Terrain) -> f64
```

## `grid.blood`: The three grids a tile map can have, and the way between cells and places in the world

```blood
/// How the cells of a map lie in the world.
@derive(Copy, Eq, Show, sack.Dump)
pub enum GridKind {
    /// Cell `(x, y)` covers the box from `(x, y)` to `(x + 1, y + 1)`, times the cell size.
    Square
    /// Squares seen from above at an angle, as diamonds.
    Isometric
    /// Hexagons with a corner at the top. Every second row stands half a cell to the right.
    HexPointy
    /// Hexagons with an edge at the top. Every second column stands half a cell higher.
    HexFlat
}

/// A grid: its kind and the size of one cell. The size of a diamond or a hexagon is that of the box around it.
@derive(Copy, Eq, sack.Saved)
pub struct Grid {
    pub kind: GridKind = GridKind.Square
    pub cell: math.Vec2 = math.Vec2.ONE
    /// For hexagons: the rows or columns with an even number are the shifted ones, and not those with an odd one.
    pub even: bool = false
}

pub fn Grid.square(size: f32) -> Grid
pub fn Grid.isometric(w: f32, h: f32) -> Grid
pub fn Grid.hex(w: f32, h: f32) -> Grid

/// The middle of a cell in the world.
pub fn Grid.center(g: Grid, x: i32, y: i32) -> math.Vec2

/// The cell that a place in the world is in.
pub fn Grid.cell_at(g: Grid, p: math.Vec2) -> (i32, i32)

/// The cells that share an edge with this one: four, or six for hexagons. Clockwise from the top, or from
/// the top right for hexagons with a corner at the top.
pub fn Grid.neighbours(g: Grid, x: i32, y: i32) -> Vec<(i32, i32)>

/// The outline of a cell in the world, anticlockwise.
pub fn Grid.outline(g: Grid, x: i32, y: i32) -> Vec<math.Vec2>
```

## `ground_budget.blood`: Pure lifetime allowances shared by source admission, drawing and paged collision

```blood
/// A fixed upper bound on the number of records emitted by the ordinary global quadtree.
/// No page residency, drawing state or allocation is involved. Invalid spacing keeps the full-grid bound.
pub fn ground_patch_capacity(size: u32, spacing: f32, detail: Detail = Detail {}) -> u64

/// Presentation capacities reserved alongside a source, independently of any graphics device.
/// They include retained CPU data, one atlas lifetime, three uploads, four views and both instance paths.
@derive(Copy, Eq, Show)
pub struct GroundDrawingMemory {
    pub slots: u64
    pub table: u64
    pub staging: u64
    pub retained: u64
    pub gpu: u64
    pub batches: u64
    pub total: u64
}

/// The complete presentation allowance for a validated source size. The source and collision reserve separately.
pub fn GroundDrawingMemory.of(build: assets.GroundBuild) -> GroundDrawingMemory fails { assets.BadGround }
```

## `ground_edit.blood`: Atomic brush requests

```blood
/// A stroke's opaque ticket. Keep it to ask `source.edit_status(ticket)`; do not ask for the stroke again.
@derive(Eq, Show, sack.Saved)
pub struct GroundEdit {
    // private state
}

/// Waiting includes an accepted stroke whose pages are ready but whose fixed-step commit has not run.
/// Expired means its bounded result window has passed; it never asks for or reapplies the stroke.
@derive(Eq, Show, sack.Saved)
pub enum GroundEditStatus { Waiting, Done, Refused(str), Expired }

/// Committed brush generation, for presentation. Pending requests leave it unchanged.
pub fn GroundStream.edit_version(s: GroundStream) -> u64

/// Lazy allowance for one whole-atlas transaction upload and its bounded metadata. Zero before editing.
pub fn GroundStream.edit_drawing_bound(s: GroundStream) -> u64

/// Queues the ordinary terrain height brush. Reads directly after this call still see the old height.
/// It applies atomically at the next `stand_on_pages`, or `finish_edits` for a game without physics.
pub fn GroundStream.edit(mut s: GroundStream, x: f32, z: f32, radius: f32, brush: Brush, strength: f32 = 1.0) -> GroundEdit

/// Queues the ordinary terrain hole brush. The whole old ground remains until its fixed-step commit.
pub fn GroundStream.dig_hole(mut s: GroundStream, x: f32, z: f32, radius: f32, open: bool = true) -> GroundEdit

/// Queues the ordinary soft material brush. None erases toward automatic placement; polling never paints twice.
pub fn GroundStream.paint(mut s: GroundStream, x: f32, z: f32, radius: f32, material: Option<u32>, strength: f32 = 1.0) -> GroundEdit

/// Queues the ordinary four-weight brush. Values are normalized with Terrain's rules when the stroke commits.
pub fn GroundStream.paint_weights(mut s: GroundStream, x: f32, z: f32, radius: f32, weights: math.Vec4, strength: f32 = 1.0) -> GroundEdit

/// Reads a ticket without starting work, changing a sample or applying the stroke again.
pub fn GroundStream.edit_status(s: GroundStream, ticket: GroundEdit) -> GroundEditStatus
```

## `ground_edit_apply.blood`: Builds every replacement against the same old stroke input, then publishes them together

```blood
/// Commits ready strokes in order in fixed_update, up to 128 page replacements per call. Poll with edit_status.
/// A physics game needs no extra call: stand_on_pages commits before reading the ground.
pub fn GroundStream.finish_edits(mut s: GroundStream, mut cx: sack.Ctx)

/// The store form for a game without physics. Call once in fixed_update, before reading edited ground.
pub trait GroundFinish {
    fn finish_edits(mut land: Self, mut cx: sack.Ctx);
}
```

## `ground_save.blood`: Durable overlays follow in-memory strokes through recorded input

```blood
/// Zero lets the host choose its default history allowance: 64 MiB on desktop, 16 MiB in a browser.
/// Current and previous heads must fit; older roots are removed first, with at most 64 retained roots.
@derive(Copy, Eq, Show, sack.Saved)
pub struct GroundSaveOptions { pub history_bytes: u64 = 0 }

/// Saved means durable, rather than merely applied in memory as edit_status.Done means.
@derive(Eq, Show)
pub enum GroundSaveStatus { Off, Waiting, Saved, Failed(str) }

/// Opens an explicitly saved source in this game's save root. Existing open/with sources do no storage work.
/// Slot names use 1 through 64 lowercase letters, digits, - or _. Use with_saved for limits.
pub fn GroundStream.open_saved(path: str, slot: str) -> GroundStream

/// Opens a saved source with source-memory and durable-history limits. Reading begins with follow, as for open.
pub fn GroundStream.with_saved(path: str, slot: str, how: GroundStreamOptions, saving: GroundSaveOptions) -> GroundStream

/// Whether every accepted stroke has reached durable storage and no stroke is waiting to apply.
/// False for an ordinary source, which intentionally has no durable store.
pub fn GroundStream.saved(s: GroundStream) -> bool

/// Requests the next group immediately and retries a failed write. Keep calling follow while waiting for saved().
/// A Save and quit button waits for Saved before asking the window to leave; this call never blocks a game hook.
pub fn GroundStream.flush(mut s: GroundStream) -> GroundSaveStatus

/// Durable status of one ticket. An old acknowledgement cannot make a newer ticket Saved.
pub fn GroundStream.save_status(s: GroundStream, ticket: GroundEdit) -> GroundSaveStatus

/// The immutable durable root named by a checkpoint. Zero is the original unedited source.
pub fn GroundStream.saved_root(s: GroundStream) -> u64

/// The latest named storage failure. Accepted dirty pages stay pinned after a failure.
pub fn GroundStream.save_problem(s: GroundStream) -> str

/// Holds this source's current durable root for the single run a host keeps. Replacing the hold releases its old root.
/// Wait for saved() first; a failed hold is named through save_problem.
pub fn GroundStream.hold_saved(mut s: GroundStream) -> bool

/// Copies the current durable world to a new empty slot. The source keeps running; wait for saved() for completion.
pub fn GroundStream.copy_saved(mut s: GroundStream, slot: str) -> bool

/// Deletes only this slot's inventory-owned revisions and resets this source to its original asset after acknowledgement.
/// Refuses while edits or writes remain; flush first so a Save and quit flow never discards accepted strokes by accident.
pub fn GroundStream.delete_saved(mut s: GroundStream) -> bool
```

## `ground_stream.blood`: Read-only ground residency

```blood
/// Default budget for a paged world's source data and the drawing and collision that use it.
pub const GROUND_MEMORY: u64 = 384 * 1024 * 1024

/// A request owned by one stream and one attempt. Reply with `supply`; a cancelled request still owns its room until answered.
@derive(Eq, Show, sack.Saved)
pub struct GroundWant {
    pub id: u64
    pub generation: u64
    pub key: Option<assets.GroundKey>
    pub path: str
    pub max_bytes: u64
    // private state
}

/// What a fine sample means. Unread ground is never a zero height or an empty cell.
@derive(Eq, Show)
pub enum GroundSample { Ready(assets.GroundValue), Waiting, Outside, Failed }

/// Owned source capacities and outstanding reservations. Reservations include both the host's raw answer and adoption scratch.
@derive(Copy, Eq, Show)
pub struct GroundMemory { pub resident: u64, pub directory: u64, pub tables: u64, pub arriving: u64, pub total: u64, pub most: u64 }

/// A stream's configurable budget and prefetch ring. The walking default fetches three pages each way.
@derive(Copy, Eq, Show)
pub struct GroundStreamOptions { pub limit: u64 = GROUND_MEMORY, pub prefetch: u32 = 3 }

/// Lets a store of paged terrain use the same one-call update form as a single component.
pub trait GroundFollow {
    /// Selects pages around world-space players through each land's Transform3, and exchanges recorded file input once in update.
    fn follow(mut land: Self, mut cx: sack.Ctx, transform: sack.Store<sack.Transform3>, eyes: [math.Vec3]);
}

/// One paged terrain component. A store uses `land.follow(mut cx, transform, [world_place])` once in update.
/// Fine collision uses `phys.stand_on_pages(mut land, transform)` before the physics step; ordinary Terrain uses `phys.stand_on`.
@derive(sack.Saved)
pub struct GroundStream {
    // private state
}

/// Opens a source with the 384 MiB walking defaults, without reading it yet.
pub fn GroundStream.open(path: str) -> GroundStream

/// Opens a source with an explicit byte limit and a prefetch ring of 0 through 3 pages each way.
/// The pause-free walking target uses 3; smaller rings are for constrained or custom hosts.
pub fn GroundStream.with(path: str, how: GroundStreamOptions) -> GroundStream

/// Named failures and limitations of this source. Nothing in gameplay depends on this diagnostic list.
pub fn GroundStream.problems(s: GroundStream) -> Vec<str>

/// The configured total byte limit.
pub fn GroundStream.limit(s: GroundStream) -> u64

/// Bytes already reserved for this source's collision caches and their builders, separate from source and drawing.
pub fn GroundStream.collision_bound(s: GroundStream) -> u64

/// How many page payloads are currently resident.
pub fn GroundStream.loaded(s: GroundStream) -> u64

/// Requests still owned by the host, including cancelled ones awaiting their last reply.
pub fn GroundStream.waiting(s: GroundStream) -> u64

/// Borrowed directory metadata, without loading any page.
pub fn GroundStream.index(s: GroundStream) -> Option<view assets.GroundIndex> from

/// Current page bounds and identity, including committed edits. The source index itself remains immutable.
pub fn GroundStream.entry(s: GroundStream, key: assets.GroundKey) -> Option<assets.GroundEntry>

/// Borrows a complete page. Pending, failed and absent pages have no payload to borrow.
pub fn GroundStream.get(s: GroundStream, key: assets.GroundKey) -> Option<view assets.GroundPage> from

/// Visits resident slots without cloning payloads. Arrival ticks are game time; priority zero is the first wanted page.
/// Cached pages outside the current selection have priority std.u32.MAX.
pub fn GroundStream.visit(s: GroundStream, read: (u32, assets.GroundPage, u64, u32) -> ())

/// The last update's game tick, for repeatable presentation fades. It never reads a platform clock.
pub fn GroundStream.tick(s: GroundStream) -> u64

/// Immutable source identity, changed when an index with different bytes is adopted.
pub fn GroundStream.revision(s: GroundStream) -> u64

/// Changes only when resident content or its requested selection changes, never with a picture or fade tick.
pub fn GroundStream.content(s: GroundStream) -> u64

/// Whether this page is pinned by the last recorded follow selection.
pub fn GroundStream.keeps(s: GroundStream, key: assets.GroundKey) -> bool

/// The last update's player places, without allocating a copy.
pub fn GroundStream.viewer_places(s: GroundStream) -> [math.Vec3]

/// A fixed upper bound on this source's capacities, including outstanding replies. Retained drawing and collision reserve separately.
pub fn GroundStream.source_bound(s: GroundStream) -> u64

/// Updates a presentation copy, cloning only changed immutable pages. The copy sends no requests and is not another live source.
pub fn GroundStream.copy_for_draw(mut into: GroundStream, source: GroundStream) fails { assets.BadGround }

/// Capacity accounting is independent of allocator observations: all retained arrays are created at their exact fixed size.
/// Tests also compare those capacities with the compiler's cap counters outside hooks. A request reserves its maximum before dispatch.
pub fn GroundStream.memory(s: GroundStream) -> GroundMemory

/// Selects required pages without doing I/O. Custom hosts use this with `take_wants` and `supply`.
/// Ordinary games use `follow`, which also exchanges recorded file input.
pub fn GroundStream.look(mut s: GroundStream, eyes: [math.Vec3])

/// Hands unsent requests to a host, after reserving the raw reply and decoding capacity for every one.
pub fn GroundStream.take_wants(mut s: GroundStream) -> Vec<GroundWant>

/// Adopts exactly the request that was answered. Late cancelled replies release room; stale, duplicate and foreign replies change nothing.
pub fn GroundStream.supply(mut s: GroundStream, want: GroundWant, move bytes: Vec<u8>, why: str = "") -> bool

/// Retries failed data without accepting replies from an old attempt. Sent old requests retain room until their answer.
pub fn GroundStream.retry(mut s: GroundStream)

/// Reads a finest-grid height and cell only when the corresponding fine page is resident.
pub fn GroundStream.sample(s: GroundStream, x: f32, z: f32) -> GroundSample

/// Confirms the update call before physics. The first cold step precedes update, so it holds without a false diagnostic.
pub fn GroundStream.require_follow(mut s: GroundStream, mut cx: sack.Ctx) -> bool

/// Selects pages around source-local places and exchanges recorded file input once in update. A store's follow takes world places and Transform3 instead.
pub fn GroundStream.follow(mut s: GroundStream, mut cx: sack.Ctx, eyes: [math.Vec3])
```

## `level.blood`: A level as data: named placements, prefabs, groups and settings, read from text or built by code

```blood
/// A level. `worlds.parse` reads one from text, `worlds.Level.new` starts an empty one, and
/// `level.text()` writes it.
pub struct Level {
    pub name: str = ""
    /// The file it came from, for messages.
    pub file: str = ""
    // private state
}

/// An empty level to fill from code.
pub fn Level.new(name: str) -> Level

/// A value for `Level.set`, as the text format has them.
pub enum Value {
    Number(f64)
    Text(str)
    /// `true`, `false`, `none`, or a variant of an enum.
    Word(str)
    /// Another placement, by name: `@gate`.
    Link(str)
    List(Vec<Value>)
}

/// Names one placement of a level that code builds.
@derive(Copy, Eq)
pub struct Spot {
    // private state
}

/// Adds a placement: `level.place("Rock", "boulder")`. `kind` is an entity type of the game or a
/// prefab, and an empty name means none. Nothing is checked before the level is loaded.
pub fn Level.place(mut l: Level, kind: str, name: str = "") -> Spot

/// Adds a placement inside another one, whose place it moves with.
pub fn Level.place_in(mut l: Level, parent: Spot, kind: str, name: str = "") -> Spot

/// Starts a prefab. Fill it with `place_in`, then place it by its name.
pub fn Level.prefab(mut l: Level, name: str) -> Spot

/// Puts a placement at a place in 2D.
pub fn Level.at2(mut l: Level, s: Spot, at: math.Vec2)

/// Puts a placement at a place in 3D.
pub fn Level.at3(mut l: Level, s: Spot, at: math.Vec3)

/// Sets one value of a placement: `level.set(rock, "velocity.x", .Number(60.0))`. It replaces the value
/// that has this key.
pub fn Level.set(mut l: Level, s: Spot, key: str, value: Value)

/// Takes the prefabs of another level, such as a file of parts that many levels share. A prefab this
/// level already has stays as it is.
pub fn Level.take_prefabs(mut l: Level, from: Level)

/// How many placements the file itself has, without what prefabs unfold to.
pub fn Level.len(l: Level) -> u64
```

## `levels.blood`: The derive that lets a world take levels

```blood
/// A world that levels can be loaded into: `@derive(sack.World, worlds.Levels)`.
///
/// The derive reads what the world already says. Every `sack.Spawns<K>` queue in it, also in a part, names
/// an entity type `K` that a level may place. The fields of `K`, of its components and of what is in them
/// are the keys a level may set. A resource of the world is what `settings` may set. There is nothing to
/// register, and a wrong name in a level is found by comparing it with these names.
///
/// The world holds a `worlds.Part`. A world that streams holds a `worlds.Attic` of its own type too:
///
/// ```blood
/// @derive(sack.World, worlds.Levels)
/// pub struct Harbour {
/// pub ids: sack.Entities = sack.Entities.new()
/// pub transform: sack.Store<sack.Transform2> = sack.Store.new()
/// pub worlds: worlds.Part = worlds.Part {}
/// pub asleep: worlds.Attic<Harbour> = worlds.Attic.new()
/// pub new_gates: sack.Spawns<Gate> = sack.Spawns.new()
/// }
/// ```
///
/// These types can stand in a level: numbers, `bool`, `str`, `math.Vec2`, `math.Vec3`, `math.Quat`,
/// `sack.Color`, `sack.Id` as `@name`, enums, structs, and `Option` and `Vec` of any of them. A field of
/// another type, and a struct whose fields are private, such as `sack.Timer` or `phys2.Shape`, keeps its default. A level that
/// names one is told so, and `worlds.guide` lists them.
@deriver(worlds.derive_levels, uses: [sack.Id, sack.World, worlds.Pass, std.Option])
pub trait Levels {
    /// The names of the entity types, with commas.
    fn kinds(probe: Option<Self>) -> str
    /// Walks over one entity of the type `kind`, and gives it its components when the walk is ready.
    fn place(mut w: Self, kind: u64, e: sack.Id, mut p: Pass)
    /// Walks over the resource `name`. False when there is none.
    fn setting(mut w: Self, name: str, mut p: Pass) -> bool
    /// The names of the resources that settings can change, with commas.
    fn setting_names(probe: Option<Self>) -> str
    /// Which of the entity types has the components of `e`, or `std.u64.MAX`.
    fn kind_of(w: Self, e: sack.Id) -> u64
    /// A new entity.
    fn spawn(mut w: Self) -> sack.Id
    /// Whether an entity lives.
    fn alive(w: Self, e: sack.Id) -> bool
    /// Exchanges the world's `worlds.Part`.
    fn swap_part(mut w: Self, mut part: Part)
    /// Exchanges the world's `worlds.Attic`. False when it has none.
    fn swap_attic(mut w: Self, mut attic: Attic<Self>) -> bool
    /// Puts an attic with an empty shelf in the place of the one it has. False when it has none.
    fn clear_attic(mut w: Self) -> bool
    /// Moves every component of `e` to the other world.
    fn carry(mut w: Self, mut to: Self, e: sack.Id)
    /// Moves every transform by `by`.
    fn shift_origin(mut w: Self, by: math.Vec3)
    /// Where `e` is, when it has a transform.
    fn where_is(w: Self, e: sack.Id) -> Option<math.Vec3>
    /// Hangs `child` on `parent`, at a place seen from it.
    fn hang(mut w: Self, child: sack.Id, parent: sack.Id, at: Local)
    /// What the world lacks for `hang`, and how to add it. Empty when it lacks nothing.
    fn cannot_hang(probe: Option<Self>) -> str
    /// An empty world of this type, after `body` has changed it. It is made in here for the reason that
    /// `sack.World.hold` gives.
    fn blank(body: (mut Self) -> ()) -> Self
    /// Reads a world that `sack.World.save` wrote, and puts it on the attic's shelf.
    fn read_shelf(mut attic: Attic<Self>, mut from: sack.Loader) fails { sack.BadSnapshot }
}

pub fn derive_levels(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `load.blood`: Loading a level into a world, and writing a world as a level

```blood
/// Reads `text` and loads it into the world: every placement becomes an entity with its components.
///
/// With a mistake in the text, nothing is loaded and `w.worlds.stage.problem` says what to change.
/// `worlds.System_for_show_problem` puts that on the screen. Use `worlds.load` to handle it in code.
pub fn open<W: Levels + sack.World>(mut w: W, text: str, file: str = "")

/// Opens a level from the asset folder. Call it in each `update`, which goes on behind a loading page. It asks for the file, and
/// says `true` once: in the call that has put everything into the world. That is the moment for what the game adds itself:
///
/// `if worlds.open_file(mut w, mut cx, LEVEL) { w.score.start = .. }`
///
/// A world that is made new opens the level again, from the file as it is then. With a mistake in the file nothing is loaded,
/// `w.worlds.stage.problem` and `cx.problems` say what to change, and the file counts as one that is missing until
/// somebody corrects it. The loading page of `engine/pages` waits for it, and names it when something is wrong with it.
/// Try: let opened = worlds.open_file(mut w, mut cx, sack.Asset { path: "first.level" })
pub fn open_file<W: Levels + sack.World>(mut w: W, mut cx: sack.Ctx, level: sack.Asset) -> bool

/// What `report` may know besides the text of a level.
pub struct Beside {
    /// The name of the file, for the messages.
    pub file: str = ""
    /// The tile sets that the game gives to `Part.add_set`.
    pub sets: Vec<TileSet> = []
}

/// What is wrong with `text` as a level of the world `W`, or an empty text. A test of a game's level is one line:
///
/// `assert worlds.report<Rocks>(LEVEL) == ""`
///
/// A level with tile maps needs the tile sets of the game. Then a wrong set, tile or sign is found too:
/// `worlds.report<Rocks>(LEVEL, sets: [cave_set()])`.
pub fn report<W: Levels + sack.World>(text: str, beside: Beside = Beside {}) -> str

/// Compares a level with the types of the world `W`, without loading it.
pub fn check<W: Levels + sack.World>(level: Level) fails { Bad }

/// Loads a level into the world. It is checked first, so a level with a mistake changes nothing. The
/// entities are there at once, and `w.worlds.find("gate")` gives them by name.
///
/// Two levels can be loaded into one world. A name that both have means the entity of the later one.
///
/// A placement inside another one hangs on it in the world's `sack.Links`, and dies with it. `sack.carry2` or
/// `sack.carry3` moves it along. Call that after what moves the parents.
pub fn load<W: Levels + sack.World>(mut w: W, level: Level) fails { Bad }

/// The world as a level: every entity that has the components of an entity type becomes a placement, with
/// what differs from the type's defaults. So a level can start as code that spawns, and go on as text:
///
/// `let text = worlds.capture(mut w, "cave").text()`
///
/// An entity that fits no type of the world is left out. A child is written where it stands, without its
/// parent. A component that was added while the game ran is not written, because no entity type has it.
/// The world stays as it is.
pub fn capture<W: Levels + sack.World>(mut w: W, name: str) -> Level

/// The entity types a level of the world `W` can place, with every key and its default value, in the format
/// of a level, and the fields that no level can write. Give it to whoever writes the level, a person or an agent.
pub fn guide<W: Levels>() -> str
```

## `lod.blood`: Levels of detail for ground, without cracks

```blood
/// How ground is divided.
@derive(Copy)
pub struct Detail {
    /// Cells on a side of the smallest patch: 8, 16 or 32.
    pub patch: u32 = 16
    /// The distance up to which the ground has all its detail. It is raised to four patches when it is less.
    pub near: f32 = 0.0
}

/// A part of the ground to draw: `cells` by `cells` quads that are `step` heights wide, from height `(x, z)` on.
@derive(Copy, Eq)
pub struct Patch {
    /// The first height it covers.
    pub x: u32
    pub z: u32
    /// Heights between two of its vertices: 1, 2, 4 and so on.
    pub step: u32
    /// Quads on a side.
    pub cells: u32
    pub level: u32
    /// Between these distances its vertices move to the next level.
    pub morph_from: f32
    pub morph_to: f32
}

/// Triangles as three indices each, for upload or for a file.
pub struct GroundMesh {
    pub positions: Vec<math.Vec3> = []
    pub normals: Vec<math.Vec3> = []
    pub indices: Vec<u32> = []
}

/// The patches to draw for a viewer at `eye`. They cover all of the ground once.
pub fn Terrain.patches(t: Terrain, eye: math.Vec3, d: Detail = Detail {}) -> Vec<Patch>

/// How far a vertex of a patch has moved to the next level: 0 not at all, 1 all the way.
pub fn Patch.morph(p: Patch, distance: f32) -> f32

/// Where the vertex `(i, j)` of a patch is, for a viewer at `eye`. A vertex shader does the same.
pub fn Terrain.vertex(t: Terrain, p: Patch, i: u32, j: u32, eye: math.Vec3) -> math.Vec3

/// The mesh of the ground for a viewer at `eye`, as one list of triangles that face up. A renderer draws the
/// patches itself. This is for tests, for files and for a renderer without shaders of its own.
pub fn Terrain.mesh(t: Terrain, patches: [Patch], eye: math.Vec3) -> GroundMesh

/// How many triangles the patches have, holes included.
pub fn triangle_count(patches: [Patch]) -> u64
```

## `page_field.blood`: Presentation samples for paged ground

```blood
/// Drawing sample choices. Exact pictures finish arrival fades; physics does not use this filtered field.
@derive(Copy, Eq, Show)
pub struct PageSample { pub minimum: u32 = 0, pub exact: bool = false }

/// Height used for drawing, with local ancestor fallback and a half-second game-tick fade. Fine physics must use `sample`.
/// Healthy pages stay exact near players; neighbours lend their known edges into missing areas. Exact pictures finish fades at once.
pub fn GroundStream.shown_height(s: GroundStream, x: f32, z: f32, how: PageSample = PageSample {}) -> Option<f32>

/// Surface normal from the same global drawing field, independent of which patch or parent supplies a vertex.
pub fn GroundStream.shown_normal(s: GroundStream, x: f32, z: f32, exact: bool = false) -> Option<math.Vec3>

/// Explicit painted coverage in the global drawing field, including neighbour halos, ancestor blending and arrival fades.
/// Automatic material rules belong to ground.Style; fine physics and authored paint queries still use `sample`.
pub fn GroundStream.shown_paint(s: GroundStream, x: f32, z: f32, exact: bool = false) -> Option<math.Vec4>
```

## `page_lod.blood`: One quadtree across an immutable paged source

```blood
/// A global fine-grid patch and the page that supplies its vertices. The page's halo belongs to its neighbours.
@derive(Copy, Eq)
pub struct PagePatch { pub page: assets.GroundKey, pub patch: Patch }

/// A global view of a paged source. Missing areas borrow ancestors; healthy areas keep their own detail.
pub struct PageView {
    pub patches: Vec<PagePatch> = []
    pub waiting: bool = true
}

/// Refuses a paged view whose detail radius could make planning grow with the full finest world.
/// Paged views allow at most eight patch widths at full detail. Ordinary Terrain keeps its existing choices.
pub fn Detail.check_pages(d: Detail, build: assets.GroundBuild) fails { assets.BadGround }

/// The global mesh without choosing supplying pages. A renderer with an uploaded root samples it through its page table.
pub fn ground_patches(build: assets.GroundBuild, eye: math.Vec3, height: f32, d: Detail = Detail {}) -> Vec<Patch> fails { assets.BadGround }

/// Plans the same global patch mesh as ordinary terrain. `height` is ground under the viewer in local metres.
/// Missing data changes only its area's supplying page. The drawing sampler blends ancestor contributions at shared global points.
pub fn page_patches(build: assets.GroundBuild, eye: math.Vec3, height: f32, available: assets.GroundKey -> bool, d: Detail = Detail {}) -> PageView fails { assets.BadGround }

/// A raw page vertex in source-local metres, for the complete-data border oracle. It uses ordinary terrain's canonical diagonal.
/// It does not blend missing-page edges; presentation must sample the global GroundStream drawing field for those.
pub fn PagePatch.vertex(p: PagePatch, page: assets.GroundPage, i: u32, j: u32, eye: math.Vec3, height: f32) -> math.Vec3
```

## `painting.blood`: Bounded tile changes use the same path in a stopped inspector and in ordinary recorded input

```blood
/// One source-local cell and its tile or automatic-ground name. Empty erases it.
@derive(std.Json)
pub struct TileCellEdit { pub x: i32, pub y: i32, pub tile: str }

/// A guarded edit of at most 4096 cells of a TilePlan's first layer, sorted by y then x without repeats.
/// `before` is TilePlan.revision. Record it with Edit.of_resource("worlds.tiles", "cells1", json).
@derive(std.Json)
pub struct TilePacket { pub entity: str, pub before: u64, pub cells: Vec<TileCellEdit> }

/// A content guard for recorded cell edits. It includes the plan, not transient gameplay changes to its built map.
pub fn TilePlan.revision(p: TilePlan) -> u64
```

## `parse.blood`: The reader of the text format

```blood
/// Reads a level. The text is not compared with a game here. `worlds.load` and `worlds.check` do that.
pub fn parse(text: str, file: str = "") -> Level fails { Bad }
```

## `pass.blood`: One walk over the fields of an entity type, which reads them from text, writes them as text, or does the same with bytes

```blood
/// A walk in progress. Derived code calls its methods, and a game has no use for it.
pub struct Pass {
    // private state
}

/// A type that is one value in a level. The numbers, `bool`, `str`, the vectors of `math`, `sack.Color` and
/// `sack.Id` have it.
pub trait Leaf {
    fn walk(mut x: Self, mut p: Pass, name: str, need: bool)
}
```

## `problem.blood`: What is wrong with a level, where it is, and what to write instead

```blood
/// One mistake in a level or another file this package reads.
@derive(Eq, Show)
pub struct Problem {
    /// The line, from 1. It is 0 for a level that was built from code.
    pub line: u32 = 0
    /// The column, from 1.
    pub column: u32 = 0
    /// What is wrong.
    pub what: str
    /// What to write instead.
    pub fix: str = ""
}

/// Every mistake that one reading found, in the order of the file.
@derive(Eq, Show)
pub struct Bad {
    /// The file's name, as the caller gave it.
    pub file: str = ""
    pub problems: Vec<Problem> = []
    // private state
}

/// All problems as text, one block for each: the place, the mistake, the fix, and the line itself.
///
/// ```text
/// harbour.level:3:8: `Rock` has no component `velocty`. Did you mean `velocity`?
/// Rock { velocty: { x: 60 } }
/// ```
pub fn Bad.text(b: Bad) -> str
```

## `regions.blood`: Regions of a world: patches of land with borders like those on a map, each with a climate

```blood
/// A kind of land, by the climate that suits it best.
@derive(Eq)
pub struct Biome {
    pub name: str
    /// From 0 for cold to 1 for hot.
    pub warm: f32
    /// From 0 for dry to 1 for wet.
    pub wet: f32
}

/// How regions lie.
@derive(Copy)
pub struct Climate {
    pub seed: u32 = 1
    /// The width of a region, about.
    pub wide: f32 = 220.0
    /// How ragged the borders are, from 0 for straight lines to 1.
    pub ragged: f32 = 0.5
    /// The width of a change from cold to hot, in regions.
    pub slow: f32 = 5.0
}

/// The region at a place.
@derive(Copy, Eq)
pub struct Region {
    /// The same for every place in the region.
    pub id: u64
    /// The place in the list of biomes.
    pub biome: u32
    /// How far it is to the border, about, in units.
    pub border: f32
    /// The middle of the region.
    pub middle: math.Vec2
}

/// The region at `(x, y)`. In 3D, `y` is the `Z` of the place.
pub fn Climate.at(c: Climate, biomes: [Biome], x: f32, y: f32) -> Region

/// The joined areas of equal values in a grid that is `width` cells wide: a number for each cell, from 0 on in the
/// order they are met, and how many cells each area has. Cells join over their four edges.
pub fn areas(values: [u32], width: u32) -> (Vec<u32>, Vec<u32>)
```

## `rooms.blood`: Rooms and corridors: a floor plan where every room can be reached

```blood
/// What a cell of a floor plan is.
@derive(Copy, Eq, Show)
pub enum Plot { Rock, Floor, Corridor, Door }

/// What to dig.
@derive(Copy)
pub struct RoomPlan {
    pub seed: u64 = 1
    pub width: u32 = 64
    pub height: u32 = 48
    /// How many rooms to try for. Fewer are dug when there is no more space.
    pub rooms: u32 = 14
    /// Cells on a side of a room.
    pub smallest: u32 = 4
    pub largest: u32 = 11
    /// Rock between two rooms, at least.
    pub gap: u32 = 3
    /// The part of the other short ways that is dug too, from 0 for a tree to 1.
    pub loops: f32 = 0.25
}

/// A room, in cells.
@derive(Copy, Eq)
pub struct Room { pub x: i32, pub y: i32, pub w: i32, pub h: i32 }
pub fn Room.middle(r: Room) -> (i32, i32)

/// A floor plan.
pub struct Dungeon {
    pub width: i32
    pub height: i32
    pub rooms: Vec<Room> = []
    /// Pairs of rooms with a corridor between them, by their places in `rooms`.
    pub links: Vec<(u32, u32)> = []
    /// Two rooms far from each other, for the start and the goal.
    pub start: u32 = 0
    pub goal: u32 = 0
    // private state
}

/// What the cell `(x, y)` is. Everything outside is rock.
pub fn Dungeon.at(d: Dungeon, x: i32, y: i32) -> Plot

/// Digs a floor plan. The same plan always gives the same rooms.
pub fn dig(p: RoomPlan) -> Dungeon

/// Which tiles to draw a floor plan with, by their numbers in the set.
@derive(Copy)
pub struct PlanTiles { pub floor: u32 = 0, pub wall: u32 = 1, pub door: Option<u32> = .None }

/// Draws the floor plan into a layer: floors, doors, and a wall around them. Rock farther away stays empty.
pub fn Dungeon.draw(d: Dungeon, mut m: TileMap, layer: u64, tiles: PlanTiles = PlanTiles {})

/// The floor plan as rows of signs, the top row first: `#` rock, `.` floor, `,` corridor and `+` door.
pub fn Dungeon.rows(d: Dungeon) -> Vec<str>
```

## `scatter.blood`: Plants and rocks on the ground, by rules, with even gaps between them

```blood
/// One kind of thing that grows or lies around, and where.
@derive(Eq)
pub struct Plant {
    pub name: str
    /// Two of them are at least this far apart.
    pub radius: f32
    /// The part of the places it can have that it takes, from 0 to 1.
    pub density: f32 = 1.0
    pub from: f32 = -1000000.0
    pub to: f32 = 1000000.0
    /// Slopes where it grows, in degrees.
    pub flat: f32 = 0.0
    pub steep: f32 = 35.0
    /// The width of its groves, or 0 to grow everywhere alike.
    pub groves: f32 = 0.0
    /// Sizes lie between these two.
    pub smallest: f32 = 0.8
    pub largest: f32 = 1.2
}

/// One plant in its place.
@derive(Copy, Eq)
pub struct Grown {
    /// Its place in the list of plants.
    pub plant: u32
    pub at: math.Vec3
    /// Its turn about `Y`, in radians.
    pub turn: f32
    pub size: f32
}

/// The plants that stand in the box from `(x0, z0)` up to `(x1, z1)`. Earlier plants in the list take their
/// places first, so put trees before bushes, and bushes before stones.
pub fn Terrain.scatter(t: Terrain, plants: [Plant], seed: u64, x0: f32, z0: f32, x1: f32, z1: f32) -> Vec<Grown>
```

## `stream.blood`: Streaming: only the part of a level near the viewers is awake, so a world can be larger than a frame allows

```blood
/// Typed storage for the entities that sleep: a second world of the same type.
pub struct Attic<W> {
    // private state
}

/// An empty attic, for the field of a world: `pub asleep: worlds.Attic<Harbour> = worlds.Attic.new()`.
pub fn Attic.new<W>() -> Attic<W>
pub fn Attic.add<W>(mut x: Attic<W>, move w: W)

/// How a level is streamed.
@derive(Copy, Eq, sack.Saved)
pub struct StreamPlan {
    /// The width of a cell.
    pub cell: f32 = 64.0
    /// A cell wakes when a viewer is this near to it.
    pub load: f32 = 160.0
    /// A cell sleeps when every viewer is farther than this. It is above `load`, so a viewer who walks to and fro
    /// at a border does not wake it again and again.
    pub unload: f32 = 200.0
    /// How many entities wake in one step, about, and how many may fall asleep in it. A family of a parent and its
    /// children is never cut. The two are counted apart, so a fast viewer cannot keep the way behind it awake.
    pub budget: u32 = 64
    /// The origin moves to the first viewer when it is farther away than this, which keeps 32-bit places exact in
    /// a large world. 0 never moves it.
    pub shift: f32 = 0.0
}

/// What a cell of the world is doing.
@derive(Copy, Eq, Show, sack.Saved)
pub enum CellState { Asleep, Waking, Awake }

/// A streamed level, and what of it is awake.
@derive(sack.Saved)
pub struct Stream {
    // private state
}

/// Every cell of a streamed level with its state, for a debug view: its place in cells, and what it does.
pub fn Part.stream_cells(p: Part) -> Vec<(i32, i32, CellState)>

/// How many entities woke in the last `worlds.stream`, and how many fell asleep.
pub fn Part.stream_work(p: Part) -> (u32, u32)

/// How many entities within the load distance are not awake yet. When it stays above 0 while a viewer moves, the
/// budget of the plan is too small for that speed, or the load distance is too short.
pub fn Part.stream_behind(p: Part) -> u32

/// Whether all that should be awake is awake, so a loading screen can end. False before the first `worlds.stream`.
pub fn Part.stream_ready(p: Part) -> bool

/// How far the origin moved in the last `worlds.stream`. Transforms and what a `sack.Camera3` looks at have moved already. Add
/// it to whatever else holds places, such as the bodies of a physics engine. The 2D camera goes along with
/// `sack.shift_camera(mut cx, w.worlds.origin_moved().truncate())`.
pub fn Part.origin_moved(p: Part) -> math.Vec3

/// The place in the level, in 64 bits, of a place in the world. They differ after the origin moved.
pub fn Part.level_place(p: Part, at: math.Vec3) -> (f64, f64, f64)

/// Reads `text` and streams it. With a mistake in the text, nothing happens and `w.worlds.stage.problem` says
/// what to change.
pub fn open_stream<W: Levels + sack.World>(mut w: W, text: str, plan: StreamPlan = StreamPlan {})

/// Starts to stream a level. Nothing wakes before the first `worlds.stream`. A level that was streamed before is
/// dropped, with its entities.
pub fn load_stream<W: Levels + sack.World>(mut w: W, level: Level, plan: StreamPlan = StreamPlan {}) fails { Bad }

/// `load_stream`, for a level from `worlds.unbake`.
pub fn stream_baked<W: Levels + sack.World>(mut w: W, move level: Baked, plan: StreamPlan = StreamPlan {}) fails { Bad }

/// Wakes what is near the viewers and lets the rest sleep, up to the budget. Call it once in `fixed_update`,
/// with the place of each viewer in the world: `worlds.stream(mut w, [at.extend(0.0)])` in 2D.
pub fn stream<W: Levels + sack.World>(mut w: W, viewers: [math.Vec3])

/// Wakes the whole level at once, for a save game or for comparing two worlds.
pub fn wake_all<W: Levels + sack.World>(mut w: W)

/// Gives an entity that the game spawned to the stream, so it sleeps and wakes like one of the level. Without
/// this it stays awake everywhere.
pub fn adopt<W: Levels + sack.World>(mut w: W, e: sack.Id)
```

## `terrain.blood`: Ground as a field of heights: changes while the game runs, holes, rays, normals and materials

```blood
/// Cells on each side of a tile of ground, the part that is drawn, streamed and rebuilt as one.
pub const GROUND_TILE: u32 = 32

/// Ground. The heights are private, so every change also keeps the bounds of the tiles right.
@derive(sack.Saved)
pub struct Terrain {
    /// Which materials the ground has, from its slope and height.
    pub materials: Vec<Material> = []
    // private state
}

/// A material and where the rules put it. The weight fades over the `soft` range beyond each limit.
@derive(Eq, sack.Saved)
pub struct Material {
    pub name: str
    /// Heights where it lies.
    pub from: f32 = -1000000.0
    pub to: f32 = 1000000.0
    /// The fade beyond `from` and `to`, in units of height.
    pub soft: f32 = 4.0
    /// Slopes where it lies, in degrees: 0 is flat and 90 is a wall.
    pub flat: f32 = 0.0
    pub steep: f32 = 90.0
    /// The fade beyond `flat` and `steep`, in degrees.
    pub soft_slope: f32 = 6.0
    /// How strongly it holds against the others.
    pub weight: f32 = 1.0
}

/// `Terrain.new` that one shapes in the stopped game: `worlds.Terrain.with_edits(64, 0.5, "yard.edits")`. The file lies in the asset
/// folder, and the first Save makes it. Fill in the ground's own heights first; the file's changes come on top of them.
pub fn Terrain.with_edits(size: u32, spacing: f32, edits: str) -> Terrain

/// Flat ground at height 0. `size` is the number of cells on a side. It is raised to the next power of two
/// from 32 to 8192, which the levels of detail need.
pub fn Terrain.new(size: u32, spacing: f32) -> Terrain

/// Cells on a side.
pub fn Terrain.size(t: Terrain) -> u32

/// Units between two heights.
pub fn Terrain.spacing(t: Terrain) -> f32

/// Units on a side.
pub fn Terrain.width(t: Terrain) -> f32

/// All heights, row by row along `X`. A physics engine takes them as a height field, with `is_open` for holes.
pub fn Terrain.heights(t: Terrain) -> [f32]

/// Height `(i, j)`. Places outside of the ground have the height of its edge.
pub fn Terrain.at(t: Terrain, i: i32, j: i32) -> f32

/// Whether the ground is open in the cell `(i, j)`. Outside of the ground everything is open.
pub fn Terrain.is_open(t: Terrain, i: i32, j: i32) -> bool

/// The height of the ground at a place, on its triangles. Outside, and in a hole, it is `.None`.
pub fn Terrain.height(t: Terrain, x: f32, z: f32) -> Option<f32>

/// The direction the ground faces at height `(i, j)`, from the heights around it.
pub fn Terrain.normal_at(t: Terrain, i: i32, j: i32) -> math.Vec3

/// The direction the ground faces at a place, blended between the four heights around it.
pub fn Terrain.normal(t: Terrain, x: f32, z: f32) -> math.Vec3

/// The slope at a place in degrees: 0 is flat.
pub fn Terrain.slope(t: Terrain, x: f32, z: f32) -> f32

/// How much of each material lies at a place. The weights add up to 1. Painted coverage blends with
/// automatic placement. Without materials the list is empty.
pub fn Terrain.weights(t: Terrain, x: f32, z: f32) -> Vec<f32>

/// The weights of `materials` for ground at a height, with a slope in degrees.
pub fn material_weights(materials: [Material], height: f32, slope: f32) -> Vec<f32>

/// Where a ray meets the ground.
@derive(Copy)
pub struct GroundHit {
    pub at: math.Vec3
    pub normal: math.Vec3
    /// Along the ray, in units.
    pub distance: f32
}

/// The first place where a ray from above meets the ground, within `reach` units. It passes through holes.
pub fn Terrain.ray(t: Terrain, from: math.Vec3, toward: math.Vec3, reach: f32) -> Option<GroundHit>

/// How a brush changes the ground.
@derive(Copy, Eq, sack.Saved)
pub enum Brush {
    /// Adds this much height in the middle. Below 0 it digs.
    Raise(f32)
    /// Pulls the ground to this height.
    Level(f32)
    /// Takes out bumps.
    Smooth
}

/// Changes the ground around a place, with a soft edge. `strength` from 0 to 1 is how far it goes at once.
pub fn Terrain.edit(mut t: Terrain, x: f32, z: f32, radius: f32, brush: Brush, strength: f32 = 1.0)

/// Opens or closes the ground in every cell whose middle is within `radius` of a place.
pub fn Terrain.dig_hole(mut t: Terrain, x: f32, z: f32, radius: f32, open: bool = true)

/// Paints a material with a soft circular brush. Weight falls to zero at the rim; repeated strokes
/// build up by `strength`, from zero to one. `.None` softly returns the cells to their automatic rules.
pub fn Terrain.paint(mut t: Terrain, x: f32, z: f32, radius: f32, material: Option<u32>, strength: f32 = 1.0)

/// Paints a mix of the first four materials with a soft brush. Positive finite weights are
/// normalised; coverage falls to the rim and builds up over repeated `strength` strokes.
/// Stored to eight-bit precision. All-zero weights softly restore automatic placement.
pub fn Terrain.paint_weights(mut t: Terrain, x: f32, z: f32, radius: f32, weights: math.Vec4, strength: f32 = 1.0)

/// Painted weights of the first four materials in a cell. Zero means automatic placement.
/// The sum is painted coverage; the rest belongs to automatic placement.
pub fn Terrain.painted(t: Terrain, i: i32, j: i32) -> math.Vec4

/// How often a tile of ground changed, so whatever was built from it knows when to build again. A tile has
/// `GROUND_TILE` cells on a side.
pub fn Terrain.version(t: Terrain, tile_x: u32, tile_z: u32) -> u64

/// A cached mark of this tile's heights and holes and its one-cell neighbours. It also distinguishes a
/// new terrain with the same edit count, so collision and drawing can reuse unchanged geometry safely.
pub fn Terrain.stamp(t: Terrain, tile_x: u32, tile_z: u32) -> u64

/// A cached mark of painted material weights in a tile. Geometry stamps stay unchanged by painting.
pub fn Terrain.paint_stamp(t: Terrain, tile_x: u32, tile_z: u32) -> u64

/// Refreshes one tile of a retained copy, including border heights and cached bounds. Returns false
/// for different sizes or spacing, or an outside tile; in that case the copy is left alone.
/// Compare all stamps before copying tiles, since their border heights overlap.
pub fn Terrain.copy_tile(mut t: Terrain, source: Terrain, tile_x: u32, tile_z: u32) -> bool

/// The lowest and the highest place of the ground.
pub fn Terrain.range(t: Terrain) -> (f32, f32)

/// Cached lowest and highest height of a 32-cell tile, including its border heights.
/// Outside tiles have an empty range at zero.
pub fn Terrain.tile_range(t: Terrain, tile_x: u32, tile_z: u32) -> (f32, f32)

/// Sets every height from its place in the world. A height that is not a number becomes 0.
pub fn Terrain.fill(mut t: Terrain, height: (f32, f32) -> f32)

/// Hills and mountains from noise.
@derive(Copy)
pub struct Hills {
    pub seed: u32 = 1
    /// The height of the highest place. The lowest is 0.
    pub height: f32 = 60.0
    /// The width of the largest hills.
    pub wide: f32 = 260.0
    /// How sharp the ridges are, from 0 for round hills to 1 for alps.
    pub ridges: f32 = 0.6
    /// How far noise bends the hills, so they do not look like noise.
    pub bend: f32 = 0.5
}

/// Shapes the ground from noise.
pub fn Terrain.shape(mut t: Terrain, h: Hills = Hills {})

/// The middle of the materials that suit hills of a height: sand, grass, rock and snow.
pub fn plain_materials(height: f32) -> Vec<Material>
```

## `tile_follow.blood`: The one-call update and draw contract of TileStream, including split and film cameras

```blood
/// Follows every whole/split camera and exchanges at most one recorded reply per call.
/// Call once after setting the cameras in update, or after camera/cine work in late_update.
/// Pass the same TileStyle to follow and draw. Drawing takes Ctx so a missed or misordered call is named.
pub fn TileStream.follow(mut s: TileStream, mut cx: sack.Ctx, how: TileStyle = TileStyle {})

/// Whether the complete camera and collision-pin selection has arrived. A ready empty sparse source is ready too.
pub fn TileStream.ready(s: TileStream) -> bool

/// Draws the resident map with the ordinary TileMap path. The context is the one API difference:
/// write `map.draw(mut cx, how)` for a stream, rather than `map.draw(mut cx.scene, cx.time.now, how)`.
/// Missing follow or camera/style changes after follow produce a readable problem instead of a silent empty picture.
pub fn TileStream.draw(s: TileStream, mut cx: sack.Ctx, how: TileStyle = TileStyle {})
```

## `tile_format.blood`: Version-one square tile pages

```blood
/// Canonical decoded bytes of a 128-cell layer page, also the maximum file size, including header and halo.
pub const TILE_PAGE_BYTES: u64 = 64 + 130 * 130 * 4

/// Maximum encoded index, including its bounded metadata and 21,845 sparse page entries.
pub const TILE_INDEX_BYTES: u64 = 64 + 65536 + 21845 * 32

/// Reserved decoding room for bounded tile metadata, including vector growth and strings.
pub const TILE_META_ROOM: u64 = 4 * 1024 * 1024

/// The immutable file of a page. Its checksum names its content; a later maker never overwrites it.
pub fn TilePageKey.path(k: TilePageKey, sum: u64) -> str

/// Checks a definition before encoding or requesting any chunks. Source cells have exact finite coordinates.
pub fn TileBuild.check(p: TileBuild) fails { BadTiles }

/// One present page. An absent entry inside the finite source bounds means known empty.
@derive(Copy, Eq, Show, sack.Saved)
pub struct TileEntry { pub key: TilePageKey, pub sum: u64 }

/// A checked finite directory. The private definition map later holds only bounded resident chunks.
pub struct TileIndex {
    // private state
}

/// Starts a directory from metadata only, normalizing its allocations through the bounded encoding.
pub fn TileIndex.new(p: TileBuild) -> TileIndex fails { BadTiles }

/// The binding shared by every page of this exact grid, bounds, set and layer definition.
pub fn TileIndex.binding(i: TileIndex) -> u64

/// The present pages, sorted by layer, y and x.
pub fn TileIndex.entries(i: TileIndex) -> [TileEntry]

/// Whether a page intersects this source's finite bounds and belongs to a layer.
pub fn TileIndex.contains(i: TileIndex, k: TilePageKey) -> bool

/// Declares one immutable page. The reader still checks its complete payload against this checksum.
/// An offline maker registers only pages it has built and validated; custom drives may generate them on demand.
pub fn TileIndex.add(mut i: TileIndex, entry: TileEntry) fails { BadTiles }

/// Finds a present page without scanning the world or its directory.
pub fn TileIndex.entry(i: TileIndex, key: TilePageKey) -> Option<TileEntry>

/// Encodes this directory. The metadata is immutable even while its private map holds resident cells.
pub fn TileIndex.bytes(i: TileIndex) -> Vec<u8>

/// Validates the bounded wire envelope before decoding metadata or allocating the page table.
pub fn TileIndex.read(raw: [u8]) -> TileIndex fails { BadTiles }

/// A validated page owns exactly one bounded payload allocation.
pub struct TilePage {
    // private state
}

/// Generates a page and its halo from global cells. Outside the source bounds is canonical empty.
pub fn TilePage.generate(i: TileIndex, key: TilePageKey, sample: (i32, i32) -> Cell) -> TilePage fails { BadTiles }

/// Checks identity, decoded checksum and every cell before adopting one fixed canonical allocation.
/// The small uniform file forms expand to the same header and cells as an ordinary raw page.
pub fn TilePage.read(raw: [u8], i: TileIndex, key: TilePageKey) -> TilePage fails { BadTiles }

/// Whether every core cell is canonical empty. Its halo can still hold a neighbour's cells.
/// Offline makers omit these cores; readers know their cells are empty from the absent index entry.
pub fn TilePage.empty_core(p: TilePage) -> bool

/// The smallest version-one file form: 68 bytes for one value everywhere, 2132 for a
/// uniform core and its exact halo, or the ordinary 67664 raw bytes. Memory and checksums stay canonical.
pub fn TilePage.file_bytes(p: TilePage) -> Vec<u8>

/// The page's identity, without exposing mutable header fields.
pub fn TilePage.key(p: TilePage) -> TilePageKey

/// The complete immutable wire bytes, without copying.
pub fn TilePage.bytes(p: TilePage) -> [u8]

/// The checksum of the cells, used in its immutable name and index entry.
pub fn TilePage.checksum(p: TilePage) -> u64

/// Whether this validated page is the exact immutable revision declared by the directory.
pub fn TileIndex.accepts(i: TileIndex, p: TilePage) -> bool

/// A local cell, including the halo at -1 and 128.
pub fn TilePage.get(p: TilePage, x: i32, y: i32) -> Cell fails { BadTiles }
```

## `tile_maker.blood`: Bounded offline tiles, from a pure chunk function or the TilePlan already used by levels

```blood
/// Builds a page from at most 36 chunks, including its neighbour halo. The function receives
/// global chunk keys; the returned chunk must have that key, 1024 cells and valid tile IDs.
pub fn TileIndex.make_page(i: TileIndex, key: TilePageKey, make: (TileBuild, u64, sack.TileChunkKey) -> Chunk) -> TilePage fails { BadTiles }

/// Reads one named placement's TilePlan after prefab expansion, without starting a game.
/// The field is `plan` unless named otherwise. Other components of that placement are left alone.
pub fn TilePlan.read(level: Level, placement: str, field: str = "plan") -> TilePlan fails { BadTiles }

/// Checks a level plan and makes metadata without building its cells. Empty or ambiguous legends
/// and overlapping automatic grounds are refused with a remedy rather than changing ordinary paint semantics.
pub fn TilePlan.source(p: TilePlan, set: TileSet) -> TileBuild fails { BadTiles }

/// Replays just a chunk's neighbourhood, in the same row/paint order as TilePlan.build.
/// Call source once first to validate the plan and set. Global coordinates keep automatic choices identical.
pub fn TilePlan.chunk(p: TilePlan, set: TileSet, key: sack.TileChunkKey) -> Chunk
```

## `tile_pages.blood`: The immutable pages of a square tile source, shared by its offline maker and live reader

```blood
/// A refused tile source, with the key or file and the line an author should change.
@derive(Eq, Show, sack.Saved)
pub struct BadTiles { pub at: str, pub why: str }

/// The complete diagnostic, including the source that needs correction.
pub fn BadTiles.text(e: BadTiles) -> str

/// A page of one layer, four by four 32-cell chunks. Coordinates may be negative.
@derive(Copy, Eq, Hash, Show, sack.Saved)
pub struct TilePageKey { pub layer: u32 = 0, pub x: i32 = 0, pub y: i32 = 0 }

/// A finite source's metadata. The map supplies the grid, set and layer properties, with no chunks.
/// Bounds are inclusive cell coordinates. The maker requests chunks separately from this definition.
pub struct TileBuild {
    pub map: TileMap
    pub bounds: (i32, i32, i32, i32) = tile_build_bounds()
}

/// The result of an offline generator entry. Its pure function is asked for only one chunk at a time.
/// `sack tiles --function mine.source --out assets/mine` calls that entry without starting the game.
pub struct TileMaker {
    pub plan: TileBuild
    pub make: fn(TileBuild, u64, sack.TileChunkKey) -> Chunk
}

/// Makes one chunk from local cell coordinates 0 through 31. It does not allocate any other chunk.
/// The offline maker supplies the global chunk key and validates every returned tile against the set.
pub fn Chunk.make(key: sack.TileChunkKey, sample: (i32, i32) -> Cell) -> Chunk

/// A cell of this chunk, in local coordinates. Outside it is empty.
pub fn Chunk.get(c: Chunk, x: i32, y: i32) -> Cell

/// Moves a complete chunk into a map and refreshes the same geometry marks that set uses.
/// Invalid layers, coordinates, lengths or tile IDs refuse before changing the map.
pub fn TileMap.put_chunk(mut m: TileMap, layer: u64, move chunk: Chunk) fails { BadTiles }

/// Moves a chunk out, releasing its cells when the caller drops it. The moved last chunk keeps a valid index.
/// Other cells and marks stay unchanged. Drawing already sorts by position, independently of chunk order.
pub fn TileMap.take_chunk(mut m: TileMap, layer: u64, key: sack.TileChunkKey) -> Option<Chunk>
```

## `tile_residency.blood`: Camera unions and generation-checked page exchange for TileStream

```blood
/// Selects complete camera regions without doing I/O. Custom drives use look, take_wants and supply.
/// A normal game calls follow once after setting all cameras; it also exchanges recorded file input.
pub fn TileStream.look(mut s: TileStream, cameras: [sack.Camera2], how: TileStyle = TileStyle {}, seconds: f32 = sack.TICK)

/// Hands unsent bounded requests to a custom drive. Each record remains reserved until supply consumes its exact answer.
pub fn TileStream.take_wants(mut s: TileStream) -> Vec<TileWant>

/// Whether adjacent pages carry identical cells everywhere their cores and halos overlap.
pub fn TilePage.agrees(a: TilePage, b: TilePage) -> bool

/// Consumes one matching answer. Stale, duplicate and foreign requests change nothing; cancelled replies only release room.
pub fn TileStream.supply(mut s: TileStream, want: TileWant, raw: [u8], why: str = "") -> bool

/// Retries named failures without dropping resident pages. Sent old attempts keep their room until answered.
pub fn TileStream.retry(mut s: TileStream)
```

## `tile_stream.blood`: Bounded, read-only square tile residency

```blood
/// Default total allowance for source data, pending replies, adoption and checkpoint copies.
pub const TILE_MEMORY: u64 = 64 * 1024 * 1024

/// The byte limit and the number of page rings outside every camera, from zero through two.
@derive(Copy, Eq, Show)
pub struct TileStreamOptions { pub limit: u64 = TILE_MEMORY, pub prefetch: u32 = 1 }

/// An exact request owned by one source and one attempt. Cancelled requests keep their room until answered.
@derive(Eq, Show, sack.Saved)
pub struct TileWant {
    pub id: u64
    pub generation: u64
    pub key: Option<TilePageKey>
    pub path: str
    pub max_bytes: u64
    // private state
}

/// An unread page never becomes an empty tile. Failed includes a bounded source diagnostic.
@derive(Eq)
pub enum TileSample { Ready(Cell), Waiting, Outside, Failed(str) }

/// Charged capacities and cross-host admission bounds, including pending replies and checkpoint copies.
/// Metadata and fixed map tables use conservative envelopes verified against real layouts in tests.
/// These are source reservations, not the process's resident working set.
@derive(Copy, Eq, Show)
pub struct TileMemory {
    pub resident: u64
    pub metadata: u64
    pub tables: u64
    pub arriving: u64
    pub checkpoint: u64
    pub total: u64
    pub most: u64
    /// Packed page capacity plus resident chunk capacity, in cells, including halos and duplicate draw cores.
    pub cells: u64
    /// Retained collision, body/group workspace, builder scratch and two collision checkpoint copies.
    pub collision: u64
}

/// One optional tile source. Follow all cameras once in update or late_update, then draw with the context:
/// `map.follow(mut cx); map.draw(mut cx)`. Ordinary TileMap.draw continues to take Scene and now.
pub struct TileStream {
    // private state
}

/// Opens a source with the 64 MiB allowance and one prefetch ring, without reading it yet.
pub fn TileStream.open(path: str) -> TileStream

/// Opens a source with explicit bounded residency. An invalid definition reports a problem and sends no I/O.
pub fn TileStream.with(path: str, how: TileStreamOptions) -> TileStream

/// Owned source capacities, host/adoption reservations and two checkpoint copies. Atlas images and frame targets stay with the host.
pub fn TileStream.memory(s: TileStream) -> TileMemory

/// The configured source limit.
pub fn TileStream.limit(s: TileStream) -> u64

/// Named bounded failures. Gameplay queries use TileSample rather than inspecting this list.
pub fn TileStream.problems(s: TileStream) -> Vec<str>

/// Resident page count, independent of how many cells the logical source contains.
pub fn TileStream.loaded(s: TileStream) -> u64

/// Outstanding requests, including cancelled ones whose host allocation is still reserved.
pub fn TileStream.waiting(s: TileStream) -> u64

/// A fine cell of a layer. Missing directory entries are known empty; unread present entries are Waiting.
pub fn TileStream.get(s: TileStream, layer: u64, x: i32, y: i32) -> TileSample
```

## `tiled.blood`: Reads maps of the Tiled map editor in its open JSON format (`.tmj` and `.tsj`)

```blood
/// A Tiled map as the types of this package.
pub struct Tiled {
    pub map: TileMap = TileMap {}
    /// The objects of all object layers.
    pub objects: Vec<TiledObject> = []
    pub properties: Vec<Property> = []
    /// The picture of each tile set, with the number of its first tile. All sets become one.
    pub pictures: Vec<TiledPicture> = []
}

/// One tile set of a file, in the one set of the map.
pub struct TiledPicture {
    pub name: str
    pub image: str
    /// The number of its first tile in `TileMap.set`.
    pub first: u32
    pub columns: u32
    pub count: u32
}

/// An object of an object layer, such as a spawn point.
pub struct TiledObject {
    pub name: str = ""
    /// Its class, which older versions of Tiled call its type. `Tiled.level` places an entity of this type.
    pub class: str = ""
    pub layer: str = ""
    /// Its lower left corner, or its point, in world units.
    pub at: math.Vec2 = math.Vec2.ZERO
    pub size: math.Vec2 = math.Vec2.ZERO
    /// Anticlockwise, in degrees.
    pub turn: f32 = 0.0
    /// The corners of a polygon or a line, from `at`.
    pub points: Vec<math.Vec2> = []
    /// The tile it shows.
    pub tile: Cell = Cell.EMPTY
    pub properties: Vec<Property> = []
}

/// Reads a map. `beside` has the text of each tile set file that the map names, by the name in the map.
pub fn read_tiled(text: str, beside: [(str, str)] = []) -> Tiled fails { Bad }

/// The objects that have a class as a level: the class is the entity type or the prefab, and each property is a
/// key, so a Tiled property `weight.kilos` sets that field. A text property that starts with `@` is a link.
pub fn Tiled.level(t: Tiled, name: str) -> Level
```

## `tiles.blood`: Tile sets and tile maps: layers of cells in chunks, animated tiles, and changes while the game runs

```blood
/// How a tile stops things.
@derive(Eq, sack.Saved)
pub enum Solid {
    No
    /// All of its cell.
    Full
    /// A convex shape in the cell, anticlockwise, from `(0, 0)` at the lower left to `(1, 1)`.
    Shape(Vec<math.Vec2>)
}

/// One picture of an animated tile.
@derive(Copy, Eq, sack.Saved)
pub struct TileFrame { pub tile: u32, pub seconds: f32 }

/// A value that a tile, a layer or an object carries for the game.
@derive(Eq, sack.Saved)
pub struct Property { pub name: str, pub value: PropertyValue }

/// What a property can be.
@derive(Eq, sack.Saved)
pub enum PropertyValue { Flag(bool), Number(f64), Text(str) }

/// One tile of a set.
@derive(Eq, sack.Saved)
pub struct Tile {
    pub name: str = ""
    pub solid: Solid = Solid.No
    /// Its own colour for solid `draw_boxes` and the palette. Pictures retain their own colours.
    pub color: Option<sack.Color> = .None
    /// Its boundary is a platform that a mover may drop through. The shape stays one-sided ground.
    pub one_way: bool = false
    /// Overrides the layer's shadow casting. Floors leave this alone; a standing wall can say `true`.
    pub casts: Option<bool> = .None
    /// The pictures it goes through, or none for a tile that stands still.
    pub frames: Vec<TileFrame> = []
    pub properties: Vec<Property> = []
}

/// The property with this name.
pub fn Tile.property(t: Tile, name: str) -> Option<view PropertyValue>

/// Tiles that belong together, with the picture they are cut from and the rules that choose among them.
@derive(Eq, sack.Saved)
pub struct TileSet {
    pub name: str = ""
    pub image: str = ""
    /// Tiles in one row of the picture. Tile 0 is its upper left one.
    pub columns: u32 = 1
    /// Rows of the image, or 0 to use enough rows for `tiles`. Tiles need no pixel-size constant.
    pub rows: u32 = 0
    pub tiles: Vec<Tile> = []
    pub autos: Vec<Auto> = []
}

/// The number of the tile with this name.
pub fn TileSet.find(s: TileSet, name: str) -> Option<u32>

/// Which tile's picture to show for `tile` at the time `now`, in seconds. `cx.time.now` is such a time.
pub fn TileSet.shown(s: TileSet, tile: u32, now: f64) -> u32

/// What one cell of a layer holds: a tile that can be mirrored and turned, or nothing.
@derive(Copy, Eq, Hash, sack.Saved)
pub struct Cell {
    // private state
}

pub const Cell.EMPTY: Cell = Cell { bits: 0 }
pub fn Cell.of(tile: u32) -> Cell
pub fn Cell.is_empty(c: Cell) -> bool

/// The number of its tile in the set.
pub fn Cell.tile(c: Cell) -> Option<u32>

/// The same cell, mirrored left to right.
pub fn Cell.flip_x(c: Cell) -> Cell

/// The same cell, mirrored top to bottom.
pub fn Cell.flip_y(c: Cell) -> Cell

/// The same cell, turned a quarter anticlockwise.
pub fn Cell.turned(c: Cell) -> Cell

/// Whether the picture is mirrored left to right and top to bottom, after `transposed` swapped its axes.
pub fn Cell.flips(c: Cell) -> (bool, bool, bool)

/// Where the point `p` of the tile, from `(0, 0)` to `(1, 1)`, is in the cell after its mirrors and turns.
pub fn Cell.carry(c: Cell, p: math.Vec2) -> math.Vec2

/// Cells on each side of a chunk.
pub const CHUNK: i32 = 32

/// A square of cells of one layer.
@derive(sack.Saved)
pub struct Chunk {
    /// Its place, in chunks.
    pub x: i32
    pub y: i32
    /// Counts the changes, so a renderer or a physics engine knows when to look again.
    pub version: u64 = 1
    // Includes tile numbers and flips. Switching a cell's picture can invalidate collision even with the same solid form.
    // private state
}

/// One layer of a map.
@derive(sack.Saved)
pub struct Layer {
    pub name: str = ""
    pub visible: bool = true
    /// Its drawing layer, or its place in `TileMap.layers` when left alone. Higher draws on top.
    pub order: Option<i32> = .None
    /// Standing things throw shadows; a tile can override this. False keeps a floor from being a wall to light.
    pub casts: bool = false
    pub opacity: f32 = 1.0
    /// Moves the picture of the layer, in world units.
    pub offset: math.Vec2 = math.Vec2.ZERO
    /// How much it moves with the camera: 1 with the world, less for a layer far away.
    pub parallax: math.Vec2 = math.Vec2.ONE
    pub properties: Vec<Property> = []
    // private state
}

/// The chunks that hold something, or once did, in the order they were made.
pub fn Layer.chunks(l: Layer) -> [Chunk]

/// A map of tiles. It has no edges: a cell that nobody set is empty.
@derive(sack.Saved)
pub struct TileMap {
    pub grid: Grid = Grid {}
    pub set: TileSet = TileSet {}
    pub layers: Vec<Layer> = []
}

/// A map with one layer.
pub fn TileMap.new(grid: Grid, move set: TileSet) -> TileMap

/// Adds a layer on top and returns its number.
pub fn TileMap.add_layer(mut m: TileMap, name: str) -> u64

/// The number of the layer with this name.
pub fn TileMap.layer(m: TileMap, name: str) -> Option<u64>

/// What a cell holds. A layer that is not there is empty.
pub fn TileMap.get(m: TileMap, layer: u64, x: i32, y: i32) -> Cell

/// Changes a cell. The version of its chunk goes up when the cell was different. `layer` must be there.
pub fn TileMap.set(mut m: TileMap, layer: u64, x: i32, y: i32, cell: Cell)

/// Fills the cells from `(x0, y0)` to `(x1, y1)`, both included.
pub fn TileMap.fill(mut m: TileMap, layer: u64, x0: i32, y0: i32, x1: i32, y1: i32, cell: Cell)

/// Draws rows of signs, the top row first, with its lower left cell at `(0, bottom)`. `legend` says which tile a
/// sign is, by the tile's name. Returns the signs that the legend does not have, or whose tile the set does
/// not have, so a map with a typing mistake shows itself.
pub fn TileMap.draw_rows(mut m: TileMap, layer: u64, legend: [(str, str)], rows: [str], bottom: i32 = 0) -> Vec<str>

/// The smallest and the largest cell that is not empty, or `.None` for an empty layer.
pub fn TileMap.bounds(m: TileMap, layer: u64) -> Option<(i32, i32, i32, i32)>

/// Every cell of a layer that is not empty, chunk by chunk.
pub fn each_cell(m: TileMap, layer: u64, f: (i32, i32, Cell) -> ())

/// Whether the place `p` is in something solid.
pub fn TileMap.is_solid(m: TileMap, layer: u64, p: math.Vec2) -> bool
```

## `unfold.blood`: Unfolds a level: every prefab is replaced by what it holds, every override lands where its path points, and every placement knows its parent and its place

```blood
/// A level unfolds to at most this many placements, so prefabs that hold prefabs cannot fill the memory.
pub const MOST_PLACEMENTS: u64 = 1000000

/// Where a placement is inside its parent, or in the level. In 2D `turn` is about `Z`.
@derive(Copy, Eq, sack.Saved)
pub struct Local {
    pub at: math.Vec3 = math.Vec3.ZERO
    pub turn: math.Quat = math.Quat.IDENTITY
    pub scale: f32 = 1.0
}

/// `inner`, seen from outside of `outer`.
pub fn Local.then(outer: Local, inner: Local) -> Local
```

## `write.blood`: The writer of the text format

```blood
/// The level as text. Reading it back gives the same level, and writing that gives the same text.
/// Comments and empty lines between statements stay.
pub fn Level.text(l: Level) -> str
```
