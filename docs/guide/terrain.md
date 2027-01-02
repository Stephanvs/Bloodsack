# Ground, islands and large terrain

### Ground from heights

`worlds.Terrain.new(32, 2.0)` asks for 32 **cells** on each side, spaced two metres apart, with 33 heights along an edge. The cell count rounds up to a power of two: asking for 33 cells gives 64 cells, not 32 cells with 33 vertices.

`sack add ground` brings the terrain renderer; `sack add phys3` brings collision. Keep `worlds.Terrain` in a component store and place each terrain with its `Transform3`. In `fixed_update`, call `w.phys.stand_on(w.terrain, w.transform)` before physics. In `main`, provide `ground.Show` after `platform.Native` and lend `ground.show(w.terrain, w.transform)` through `platform.play_with`. Those two calls use the same triangles and the same origin: the first height is at local X=0,Z=0. Put the terrain where you want it once; no separate drawing offset or `NamedModel` is needed.

If your world also contains `worlds.Part` for levels, use its `worlds.ground` store instead of adding another `Store<worlds.Terrain>`.

### Shaping ground while it stands still

<!-- find: Shape ground, terrain brush, terrain materials inspector, ground material colour, empty material palette. -->

Drag the brush sliders or type **Radius (metres)**, **Strength** and **Soft edge**
beside them. Radius accepts 0.1 to 64 metres, strength 0.05 to 30, and softness 0
to 1. Invalid text leaves the last valid brush setting and names the allowed range.
**Review edits** and **Save edits** stay above messages and the scrolling controls.

Make an ordinary terrain with the name of a file for its edits: `worlds.Terrain.with_edits(64, 0.5, "yard.edits")`.
Finish creating the base heights and materials before its first frame, as above. The derived
world loads `assets/yard.edits` before gameplay can step. A missing file starts with the base;
the first Save creates it. Keep the same `ground.show` and `phys.stand_on` calls. No extra
game hook is needed for sculpting.

Run with `sack run --inspect`, Stop, then choose **Shape ground**. Size is the brush radius in
metres, Strength controls its rate, and Soft edge fades its rim. Gold shows the outside and
blue the full-strength centre. Drag, or hold the mouse still while pressing, to apply a brush:

- **Raise** makes a hill; **Lower** digs a dip.
- **Flatten** takes the height under the pointer at the start of the drag, useful for a house site.
- **Smooth** softens height changes using neighbouring samples.
- **Material** paints one of the first four terrain materials, useful for a path.

Name each material once, in `land.materials`; the brush uses those names. Give
`ground.Style.layers` the pictures or colours in the **same order**. These describe
different things: the terrain owns saved material identity and height/slope rules,
while a drawing style can change between views without changing the saved ground.
An empty palette shows the setup line to add and refuses a stroke until names exist.

This complete game needs `sack add ground`. Run it with the inspector, Stop,
choose Shape ground, then Material and **Path**. Paint, Review edits and Save edits.
The next ordinary desktop or browser run loads `yard.edits` without the inspector.

<!-- program: painted_ground -->
```blood
namespace guide.painted_ground

@derive(sack.World)
pub struct Yard {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub terrain: sack.Store<worlds.Terrain> = sack.Store.new()
}

impl sack.Game for Yard {
    fn start(mut _cx: sack.Ctx) -> Yard {
        let w = Yard {}
        let e = w.ids.spawn()
        let land = worlds.Terrain.with_edits(64, 0.5, "yard.edits")
        land.materials = [worlds.Material { name: "Grass" }, worlds.Material { name: "Path", weight: 0.0 }]
        w.terrain.add(e, move land)
        w.transform.add(e, sack.Transform3.at(math.Vec3.new(-16.0, 0.0, -16.0)))
        w
    }
    fn draw(w: Yard, mut cx: sack.Ctx) {
        cx.scene.look(math.Vec3.new(20.0, 24.0, 28.0), math.Vec3.ZERO)
        cx.scene.day(17.0)
    }
}

/// Rendering slots follow the terrain's Grass, Path order; they need no duplicate names.
pub fn style() -> ground.Style {
    ground.Style { high: 100.0, layers: [
        ground.Layer { color: sack.Color.rgb(0.14, 0.29, 0.19) }
        ground.Layer { color: sack.Color.rgb(0.42, 0.29, 0.15) }
    ] }
}

test "the named Path slot paints the same slot that drawing reads" {
    let cx = sack.Ctx {}
    let w = sack.Game.start<Yard>(mut cx)
    let .Some(land) = w.terrain.one() else { return assert false }
    let land = land.to_owned()
    assert land.materials[1].name == "Path"
    land.paint(16.25, 16.25, 1.0, .Some(1))
    assert ground.weights(land, 16.25, 16.25, style()).y > 0.99
}
```

<!-- window: painted_ground -->
```blood
pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native, ground.Show } {
        platform.play_with<Yard>("painted-yard", platform.DesktopOptions {}) { w =>
            ground.show(w.terrain, w.transform, guide.painted_ground.style())
        }
    }
}
```

One drag is one Undo. The stopped picture and terrain collision refresh without stepping the
game. Brush heights round to 0.0001 metre in the terrain's local grid before they are displayed
or recorded. Returning within that distance of an original base height restores that exact
base value and removes its file entry. The base itself is never rounded.

Choose **Review edits**, then **Save edits**. The small text file records final heights and
material weights, so it can be reviewed in Git. Save compares the original bytes and refuses
an external change while retaining your draft. Ordinary desktop and browser builds load the
same asset; the inspector is not needed to play it. **Reload and restart** reads the asset into
a fresh run and discards the current run's history. A restored snapshot needs that reload
before it can save authored edits.

An explosion crater or hole made by the game is not an authored edit. A brush refuses a
32-cell chunk changed during play, including its neighbouring sampling halo, and names the
chunk. Sculpting elsewhere is still possible. **Go** keeps play's craters and holes and adds
the accepted sculpting elsewhere. Restarting loads the authored base and edits alone; the
game can then make its changes again.

Changing the generating code or source height image can invalidate an edits file. The loader
refuses it rather than moving its edits onto a different base. To keep the old sculpting,
restore the old generating code or image and choose Reload and restart. To begin on the new
base, keep the old file, change the name to a new one such as `"yard-v2.edits"`
that does not exist in assets, and restart. Sculpt and Save that new file. There is no automatic
rebase or conversion of the old edits yet.

This tool currently edits resident `worlds.Terrain`, from 32 to 8192 cells per side. One drag
can change at most 65,536 samples over at most 65,536 brush moves, with an 8 MiB final packet.
One edits file holds at most 1,048,576 changed samples and 16 MiB. A smaller brush or shorter
drag resolves a gesture limit. Only the first four materials can be painted. Paged
`GroundStream` sculpting remains a separate delivery. [Pictures, measurements and file format](../design/research/design-view-ordinary-sculpt.md).

<!-- program: ground_heights -->
```blood
namespace guide.ground_heights

@derive(sack.World)
pub struct Island {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub terrain: sack.Store<worlds.Terrain> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
}

test "the terrain's placed origin belongs to both drawing and collision" {
    let w = Island {}
    let e = w.ids.spawn()
    let t = worlds.Terrain.new(32, 2.0)
    t.fill { x, _ => x * 0.05 }
    let at = sack.Transform3.at(math.Vec3.new(10.0, 3.0, -7.0))
    w.transform.add(e, at)
    w.terrain.add(e, move t)
    w.phys.stand_on(w.terrain, w.transform)
    let point = at.to_world(math.Vec3.new(5.0, 0.25, 7.0))
    assert w.phys.space.ray(point.add(math.Vec3.Y.scale(10.0)), point.sub(math.Vec3.Y)) is .Some(hit) && (hit.distance - 10.0).abs() < 0.001
    w.terrain.edit(e) { mut t => t.dig_hole(5.0, 7.0, 2.0) }
    w.phys.stand_on(w.terrain, w.transform)
    assert w.phys.space.ray(point.add(math.Vec3.Y.scale(10.0)), point.sub(math.Vec3.Y)) is .None
}
```

This island combines both recipes. Add `worlds`, `ground` and `phys3`. Save the text of `CRATES` as `assets/island.level`; the test supplies those same file bytes without a disk. The level chooses X and Z. After it opens, the game samples the terrain in its local coordinates and lifts each crate's centre half a metre above that surface. A tree whose origin is at its roots would use no half-metre offset. This also works when the terrain's placed origin is not zero.

A centred model can still belong to a rooted entity: a four-metre crown uses `sack.Mesh { model: sack.BALL, stretch: math.Vec3.splat(4.0), offset: math.Vec3.new(0.0, 2.0, 0.0) }`. Its level position stays at the roots; the entity transform turns and scales the visual offset. `Mesh.stretch` does not scale that offset, and colliders keep their own origin. Drawing, bounds, picking and level-builder surface hits agree. [A complete rooted-tree test](../../examples/worlds_check/mesh_origin_tests.blood) shows the default without a per-tree height correction.

<!-- program: island_level -->
```blood
namespace guide.island_level

const LEVEL: sack.Asset = sack.Asset { path: "island.level" }
const ORIGIN: math.Vec3 = math.Vec3 { x: -16.0, y: 1.0, z: -16.0 }
const CRATES: str = """
Crate { at: [-3, 0, 1] }
Crate { at: [4, 0, -2] }
"""

@derive(sack.Component)
pub struct OnLand {}

@derive(sack.Entity)
pub struct Crate {
    pub transform: sack.Transform3
    pub on_land: OnLand = OnLand {}
    pub mesh: sack.Mesh = sack.Mesh { model: sack.BOX, color: sack.Color.rgb(0.5, 0.25, 0.08) }
}

@derive(sack.World, worlds.Levels)
pub struct Island {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub mesh: sack.Store<sack.Mesh> = sack.Store.new()
    pub on_land: sack.Store<OnLand> = sack.Store.new()
    pub crates: sack.Spawns<Crate> = sack.Spawns.new()
    pub worlds: worlds.Part = worlds.Part {}
    pub phys: phys3.Part = phys3.Part {}
}

impl sack.Game for Island {
    fn start(mut cx: sack.Ctx) -> Island {
        let w = Island {}
        let land = worlds.Terrain.new(32, 1.0)
        land.fill { x, z => std.f32.max(3.0 - ((x - 16.0) * (x - 16.0) + (z - 16.0) * (z - 16.0)) * 0.04, -4.0) }
        let e = w.ids.spawn()
        w.transform.add(e, sack.Transform3.at(ORIGIN))
        w.worlds.ground.add(e, move land)
        w
    }
    fn update(mut w: Island, mut cx: sack.Ctx) {
        if worlds.open_file(mut w, mut cx, LEVEL) {
            let .Some(land) = w.worlds.ground.one() else { return }
            sack.each2(mut w.transform, w.on_land) { _, mut at, _ =>
                let local = at.pos.sub(ORIGIN)
                if land.height(local.x, local.z) is .Some(y) { at.pos.y = ORIGIN.y + y + 0.5 }
            }
        }
    }
    fn fixed_update(mut w: Island, mut cx: sack.Ctx) {
        w.phys.stand_on(w.worlds.ground, w.transform)
        phys3.step(mut w.phys, mut w.transform, mut cx)
    }
    fn draw(w: Island, mut cx: sack.Ctx) {
        cx.scene.look(math.Vec3.new(26.0, 22.0, 32.0), math.Vec3.ZERO)
        cx.scene.day(12.0)
        cx.scene.model(sack.BOX, sack.Transform3.at(math.Vec3.new(0.0, -0.2, 0.0)), stretch: math.Vec3.new(50.0, 0.2, 50.0), color: sack.Color.rgb(0.03, 0.2, 0.3))
        sack.draw_meshes(mut cx, w.transform, w.mesh)
    }
}

test "the file props rest on the same placed terrain that drawing and physics use" {
    let files: Map<str, Vec<u8>> = Map.new()
    files.insert(LEVEL.path.clone(), std.bytes.of_str(CRATES))
    let t = sack.headless<Island>(files: files)
    t.step(5)
    assert t.world.worlds.ground.len() == 1
    assert t.world.on_land.len() == 2
    let .Some(land) = t.world.worlds.ground.one() else { return assert false }
    sack.read2(t.world.on_land, t.world.transform) { _, _, at =>
        let local = at.pos.sub(ORIGIN)
        let .Some(y) = land.height(local.x, local.z) else { return assert false }
        assert (at.pos.y - ORIGIN.y - y - 0.5).abs() < 0.0001
        assert t.world.phys.space.ray(at.pos, at.pos.sub(math.Vec3.Y.scale(4.0))) is .Some(hit) && (hit.distance - 0.5).abs() < 0.001
    }
    assert t.problem_text() == ""
}
```

<!-- window: island_level -->
```blood
pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native, ground.Show } {
        platform.play_with<Island>("island", platform.DesktopOptions {}) { w => ground.show(w.worlds.ground, w.transform) }
    }
}
```

The physics part keeps its own chunk cache and saves it; an unchanged call allocates nothing and rebuilds nothing. Edits and holes refresh the affected chunks, including their seams. Removing the terrain or its transform removes its collision. Drawing chooses levels of detail and culls against each camera and each light, so an off-camera hill still casts a shadow. `ground.Style` changes the plain surface colour, roughness or detail. GPU heights and holes upload again only after an edit; a world without terrain adds no passes or resources. Own ground types can implement `sack.HeightGround` for physics.

For ground materials, give that same call a `ground.Style { layers: [...] }`. Each `ground.Layer` has `picture`, `normal`, optional `height`, `roughness` and `size` in world metres. Image paths are relative to the assets folder. Steep ground takes the same pictures from the sides, blending at most two projections with the slope; their normal maps turn with them. Flat ground keeps its top-only program. Both forms use world distances across page boundaries and levels. No painting is needed: the first material covers low ground, the second takes over above `Style.high` (12 metres), and the third covers slopes above `Style.steep` (40 degrees). `height_fade` and `slope_fade` soften those boundaries. A fourth material is for paint.

In a browser, the first picture shows each layer's average colour while its full material prepares. Fine colour marks and normal relief blend in over 300 milliseconds when ready, while the title and game continue. Ordinary and paged terrain keep the same layer placement, paint and shadows through this change. Desktop and exact pictures use the full material directly.

`t.paint_weights(x, z, radius, math.Vec4.new(0.25, 0.75, 0.0, 0.0))` paints a mix with a soft rim. Its optional last argument is strength, from zero to one; repeated strokes build up coverage. `t.paint(x, z, radius, .Some(index), 0.2)` softly paints one material. All-zero weights or `.None` softly erase it. Coverage is saved to eight-bit precision; the uncovered share keeps automatic placement. `ground.weights(t, x, z, style)` reads the blended weights before picture-height blending.

Picture height, or brightness without a height map, keeps detail along material seams. Small, slow variation breaks straight height and slope boundaries. Offset samples turn too. Two scales eightfold apart blend by the pixel footprint and the image's actual dimensions. Fine grain remains while the 16x anisotropic sampler can resolve it; farther away, the repeat grows rather than shrinking into rows. Colour always samples the picture. Normal and height relief weaken in proportion to the growing sample size. Material images use mip chains; normal and height mips filter numeric data. Empty `layers` keeps the plain shader and does not allocate a paint buffer. The browser build carries the same `ground.Show` and the original `platform.play_with` loan. Hosts with separate frame calls use `ground.keep_ground()` and `ground.drop_ground(handle)` through `render.Retained`; ordinary desktop scopes need no handle. [The browser example](../../examples/web_ground_check/README.md) includes dig, paint and graphics-device recovery.

For a browser build, the drawing callback uses its world argument and values created inside the
callback. Keep shared drawing state in the world. Name public helpers with their namespace, such as
`island.show_all(w)`. A callback that captures a value from `main` or calls a helper without its
namespace is refused at that place in the game's source, with the replacement to write.

### A terrain source larger than memory

`sack terrain --heightmap hills.r16 --low -20 --high 700 --out assets/hills` builds checked,
read-only pages. Raw `.r16` and `.raw` files contain little-endian 16-bit heights; their dimensions
are square unless both `--width` and `--height` are given. Binary 16-bit PGM works too. Height
pictures are read in row segments. `--function valley.page --pages 8` instead calls a public
`(assets.GroundBuild, assets.GroundKey) -> assets.GroundPage` function for each finest page;
[the small example](../../examples/ground_source_check) supplies heights, holes and materials.
The builder derives parents and checks borders before publishing `land.ground-index`.
`sack check` validates the source, and `sack bake` copies its files one at a time.

Keep `worlds.GroundStream.open("hills/land.ground-index")` as a component, and call
`w.land.follow(mut cx, w.transform, [player_place])` once in update, with player places in world
coordinates. This single call exchanges recorded file answers and selects nearby pages. The default source budget is
384 MiB; `GroundStream.with(path, limit: 256 * 1024 * 1024, prefetch: 1)` changes it. Missing data
is `GroundSample.Waiting`, never a zero-height surface. A single component's `follow` takes
source-local places instead, for custom hosts.

Before each fixed physics step, write `w.phys.stand_on_pages(mut w.land, w.transform)`.
It pins fine data for enabled bodies, sleeping groups and movers, including bodies added straight
to `w.phys.space`. Unavailable fine chunks hold the affected contact or joint group at its safe
place, with velocity and joints intact; other groups continue. Parent pages are for drawing and
never stand in for fine collision. Ordinary `Terrain` keeps its read-only `stand_on` call.
Call after authored moves and before car queries. A custom `step_for` or `begin_step_for` passes
the same seconds as a third argument to `stand_on_pages`.

This complete game walks over a file-backed source. Build its immutable pages once with
`sack terrain --function guide.wide_land.page --pages 8 --out assets/hills`, then run its `main`.
W or the up arrow moves along the camera's `+Z`; A and D move sideways. Replace the small
source formula with a height picture or another page function for your game.

<!-- program: wide_land -->
```blood
namespace guide.wide_land

/// Global coordinates match on both sides of every page border.
pub fn height(x: f32, z: f32) -> f32 {
    12.0 * std.f32.sin(x / 80.0) + 8.0 * std.f32.sin(z / 65.0)
}

/// The offline builder calls this for fine pages, then derives and checks their parents.
pub fn page(plan: assets.GroundBuild, key: assets.GroundKey) -> assets.GroundPage fails { assets.BadGround } {
    assets.GroundPage.generate(plan, key) { x, z =>
        assets.GroundValue { height: height(x.to_f32() * plan.spacing, z.to_f32() * plan.spacing), weights: 255 }
    }?
}

@derive(sack.World)
pub struct Wide {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub land: sack.Store<worlds.GroundStream> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
    pub player: Option<sack.Id> = .None
}

impl sack.Game for Wide {
    fn start(mut _cx: sack.Ctx) -> Wide {
        let w = Wide {}; let land = w.ids.spawn(); let player = w.ids.spawn()
        w.transform.add(land, sack.Transform3 {})
        w.land.add(land, worlds.GroundStream.open("hills/land.ground-index"))
        w.transform.add(player, sack.Transform3.at(math.Vec3.new(64.0, height(64.0, 64.0) + 0.91, 64.0)))
        w.phys.mover.add(player, phys3.Mover {})
        w.player = .Some(player)
        w
    }
    fn update(mut w: Wide, mut cx: sack.Ctx) {
        let places: Vec<math.Vec3> = []
        if w.player is .Some(e) && w.transform.get(e) is .Some(t) { places.push(t.pos) }
        w.land.follow(mut cx, w.transform, places)
    }
    fn fixed_update(mut w: Wide, mut cx: sack.Ctx) {
        let way = cx.input.move_dir()
        if w.player is .Some(e) {
            w.phys.mover.edit(e) { mut m => m.velocity = math.Vec3.new(way.x * 8.0, -3.0, way.y * 8.0) }
        }
        w.phys.stand_on_pages(mut w.land, w.transform)
        phys3.step(mut w.phys, mut w.transform, mut cx)
    }
    fn draw(w: Wide, mut cx: sack.Ctx) {
        if w.player is .Some(e) && w.transform.get(e) is .Some(t) {
            cx.scene.look(t.pos.add(math.Vec3.new(0.0, 0.75, -1.0)), t.pos.add(math.Vec3.new(0.0, 2.0, 40.0)))
        }
        cx.scene.sun(math.Vec3.new(-0.5, -0.75, -0.3))
    }
}

test "unread ground holds the player without losing the wish to move" {
    let t = sack.headless<Wide>(); t.hold(.W); t.step(60)
    let .Some(e) = t.world.player else { assert false; return }
    assert t.world.phys.waiting_on_pages(e)
    assert t.world.transform.get(e) is .Some(at) && at.pos.z == 64.0
}

test "the player crosses a fine page border on real supplied height bytes" {
    let build = assets.GroundBuild { pages: 2 }; let index = assets.GroundIndex.new(build)?
    let files: Map<str, Vec<u8>> = Map.new()
    for level in 0..build.levels()? { for z in 0..build.pages >> level { for x in 0..build.pages >> level {
        let key = assets.GroundKey { level, x: x.to_i32(), z: z.to_i32() }
        let p = page(build, key)?; index.add(p)?
        let entry = index.entry(key) ?? { assert false; return }
        files.insert("hills/${entry.path()}", p.bytes().to_vec())
    } } }
    files.insert("hills/land.ground-index", index.bytes()?)
    let t = sack.headless<Wide>(files: move files); t.step(180)
    let .Some(e) = t.world.player else { assert false; return }
    assert !t.world.phys.waiting_on_pages(e)
    t.hold(.W); t.step(600)
    let at = t.world.transform.get(e) ?? { assert false; return }
    assert at.pos.z > 128.0 && at.pos.y > height(at.pos.x, at.pos.z) + 0.7
    assert t.world.phys.mover.get(e) is .Some(m) && m.grounded
}
```

The window lends the same land to `ground.Show` each picture:

<!-- window: wide_land -->
```blood
pub fn main() -> u8 needs { platform.Computer } {
    let how = platform.DesktopOptions { assets: "assets" }
    try {
        provide { platform.Native, ground.Show, platform.Desktop(how), std.sys.Threads.Live } {
            sack.run_with<Wide> { w => ground.show(w.land, w.transform) }?
        }
        0
    } catch { _ => 1 }
}
```

Add `assets`, `worlds`, `ground` and `phys3` to the game's packages, beside `sack` and
`platform`. The hooks still read no files themselves. For a car, add `phys3.Car.four(half: ...)`
beside its dynamic body and collider, set throttle and steering, and keep the same follow and step
calls. After each step, `w.phys.waiting_on_pages(e)` distinguishes a terrain-file hold from a wall
or a resting body.

Initial collision streaming builds at most two fine chunks per source per call and reuses bounded local mesh slots.
Its source pins, meshes, metadata, one builder and checkpoint scratch share the source limit.
Followed player places get room first, then nearby awake bodies and distant sleepers. Bodies whose
complete ranges do not fit wait individually; a crowded source does not pause a served player.
The wait diagnostic keeps one current line with a body count and the latest missing chunk.
Snapshots store canonical fine samples and immutable keys and stamps, then rebuild the same mesh
slots before stepping. Only the ground's samples count against its checkpoint allowance; ordinary
body state keeps its usual snapshot path. A source checkpoint that cannot fit its own available
room is refused before its large copies, and raising its limit can help. Restoring currently makes
a temporary copy of the old world's expanded meshes; incremental world checkpoints remain future work.

Provide `ground.Show` and lend `ground.show(w.land, w.transform)` in the normal drawing callback.
One global patch mesh covers the source. Missing areas borrow parents while healthy areas keep
their own detail. Heights and painted coverage blend near missing edges and fade in over 30 game
ticks after upload; exact pictures finish fades immediately. Initial streaming uploads at most one
page per picture. Drawing reserves its CPU copies, atlas and pending uploads under the same source limit,
and names a budget that is too small. Paged `Detail.near` allows at most eight patch widths;
reduce it or increase `Detail.patch` when that limit is named.

Distant sun maps use selected resident pages. Recorded follow requests spend at most one eighth
of the same limit on their casters, after player pages, using height error in map texels and a
minimum solar height of 15 degrees. This gives the best available detail within memory, with a
0.2 texel selection aim rather than a promise. A settled bound above one texel names actions;
smaller bounds need no warning within the map's filtered footprint. Better arrivals enter
the next normal map round; they do not restart it every picture. Ordinary and paged terrain can
both be shown in one picture, each with its own style.

Both kinds draw patches as instances, grouped by mesh size. Selection is shared by the surface
and four near maps of each view. Cached records and three fenced upload slots stay within the
paged source's limit. A busy upload ring sends groups of at most 64 patches through uniforms for that picture without
waiting. Recorded file answers enter the source at most one per update, so simultaneous arrivals
spread their validation and drawing copies over successive updates.

The default 384 slots support the four players of a split picture. One player gets the complete
three-page prefetch ring at every level. Four widely separated players keep the pages under their
feet; if complete rings exceed the slots, shadow pages go first and distant player rings shrink
evenly. Reduce `prefetch` for complete smaller rings. An old saved stream shape is refused by name
after a cache-layout change.

The 16-km rough-landscape proof walks at 8 m/s and drives a real car at 30 m/s, including a
two-second, 8-MiB/s file host. Missing required fine data still holds safely; these are measured
routes and delivery limits, not a promise for arbitrary speed, disk stalls or terrain.
[The paging record](../design/world-pages.md) has the pictures and measured limits.

### Digging and painting paged ground

`source.edit(x, z, radius, worlds.Brush.Raise(-2.0))` queues the same brush as ordinary terrain;
`Level(height)` and `Smooth` work too. `dig_hole`, `paint` and `paint_weights` queue holes and
materials. Coordinates and radius are source-local metres. Each call returns a ticket;
`source.edit_status(ticket)` answers `Waiting`, `Done`, `Refused(why)` or `Expired`. Keep the
ticket while waiting. Polling never applies a stroke again.

The existing `w.phys.stand_on_pages(mut w.land, w.transform)` commits ready strokes before
collision queries and the fixed step. A game without physics calls `w.land.finish_edits(mut cx)`
in `fixed_update`. Requests may come from `update`; samples stay old until that commit. Ready
strokes keep their order, and a missing page holds the complete front stroke. A refused brush
changes nothing. Bounds, halos, parents, collision and riders change together; paint keeps its
collision meshes. The whole visual change publishes together when its upload can proceed, with
fresh picture history. Distant sun maps take it in their next normal round.

The queue and retained dirty pages are bounded. A request that cannot fit names the smaller
brush or larger source limit it needs. Edits and pending tickets survive snapshots and recorded
replay. Ordinary `open` retains edited pages in this run. [Proof and measured costs](../design/research/ground-edits.md).

For saved ground on desktop or in a browser, use `worlds.GroundStream.open_saved("land.ground-index", "slot-1")`.
Keep the same follow and physics calls. Digging applies without waiting for storage; a background
group commit writes the newest dirty pages once and publishes one head for all completed strokes.
`source.saved()` means everything is durable; `source.save_status(ticket)` answers for one recent
ticket. `Done` from `edit_status` still means applied in memory.

For Save and quit, call `source.flush()` once, keep updating and following,
and leave only after `source.saved()`. The call never blocks a game hook. A failure appears in
`save_problem()` and `problems()`; accepted pages stay in memory, and another `flush()` retries
the identical transaction safely. Normal saving starts a group every 30 update frames when dirty,
so a crash usually loses less than a second of digging plus a slow write's delay. A stalled store
eventually refuses new dirty pages by name; it never silently drops an accepted stroke.

`with_saved(path, slot, source_options, worlds.GroundSaveOptions { history_bytes: 64 * 1024 * 1024 })`
sets the history allowance. Desktop defaults to 64 MiB, browsers to 16 MiB. Current and previous heads stay; oldest
other roots go first, with at most 64 retained roots. A checkpoint whose root has expired names
`history_bytes`; raise it before keeping older checkpoints. `hold_saved()` protects the current
root for one kept run; wait for its acknowledgement before `save.keep_run`. Automatic kept runs
do not yet make that hold themselves. `copy_saved("slot-2")` copies to an empty slot;
`delete_saved()` resets this slot once its reads and writes have finished. Wait for `saved()`
after either request. Slot names use lowercase letters, digits, `-` and `_`.
The browser puts each complete group in one IndexedDB transaction, in a worker loaded only for
saved ground. Another tab's stale write refuses and asks to reopen the slot. Blocked storage,
quota and a database deleted while playing have named failures; digging stays in memory.
Private windows discard their storage on close, and clearing site data removes it. A browser
without a permanent-storage grant shows that limitation. Losing the graphics device does not
cancel writes. Hiding the page asks for a flush once without waiting; closing it may abort that
transaction. Use `flush()` and wait for `saved()` for Save and quit.
[Storage proof and limits](../design/research/ground-saving.md).

### Paint a terrain material

<!-- find: paint ground textures, paint terrain materials, blend the ground surface. -->

`sack add worlds` brings the terrain source. Its four material slots are numbered 0 through 3. Queue a soft brush in source-local metres, keep its ticket, and poll it. `None` erases the override toward automatic placement. For a four-way blend use `paint_weights`. The existing `stand_on_pages`, or `finish_edits` without physics, commits it in `fixed_update`; follow the source in `update` so missing pages can arrive.

<!-- program: paint_ground -->
```blood
namespace guide.paint_ground

fn paint(mut source: worlds.GroundStream, at: math.Vec2, material: u32) -> worlds.GroundEdit {
    source.paint(at.x, at.y, 2.0, .Some(material))
}

test "a paint request waits for the source and polling does not commit it twice" {
    let source = worlds.GroundStream.open("land.ground-index")
    let ticket = paint(mut source, math.Vec2.ZERO, 1)
    assert source.edit_status(ticket) is .Waiting && source.edit_version() == 0
    assert source.edit_status(ticket) is .Waiting && source.edit_version() == 0
}
```

## What next

[Back to the first hour](../guide.md), or continue with [Levels and tile rooms](levels.md).
