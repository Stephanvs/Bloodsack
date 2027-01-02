# Components and systems

## 1. A world, a system and a test

A game is one struct, the world. Each kind of data that things carry is a component, and the world has one `sack.Store` for each. A system is a function. Its parameters say which stores it reads and which it changes.

A world holds data and no functions. That is what lets the engine save it, replay it, show it and share it between threads. If your game has to pick one of several functions, keep the choice in the world as an enum, and let one function answer it with a `match`. The compiler then tells you when a case has no answer.

<!-- program: first -->
```blood
namespace guide.first

/// How fast it falls, and how high it is.
@derive(Copy, sack.Component)
pub struct Ball { pub height: f32 = 10.0, pub speed: f32 = 0.0 }

@derive(sack.World)
pub struct Drop {
    pub ids: sack.Entities = sack.Entities.new()
    pub ball: sack.Store<Ball> = sack.Store.new()
}

/// Every game has these three lines. They name its world.
@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Drop, mut cx: sack.Ctx) }

/// Pulls every ball down.
@derive(System)
fn fall(mut ball: sack.Store<Ball>, time: sack.Time) {
    sack.each(mut ball) { _, mut b =>
        b.speed += 9.8 * time.dt
        b.height = std.f32.max(b.height - b.speed * time.dt, 0.0)
    }
}

impl sack.Game for Drop {
    fn start(mut cx: sack.Ctx) -> Drop {
        let w = Drop {}
        let e = w.ids.spawn()
        w.ball.add(e, Ball {})
        w
    }
    fn fixed_update(mut w: Drop, mut cx: sack.Ctx) { System_for_fall(mut w, mut cx) }
}

test "a ball lands within two seconds" {
    let t = sack.headless<Drop>()
    t.step(60)
    assert t.world.ball.one() is .Some(b) && b.height > 0.0
    t.step(60)
    assert t.world.ball.one() is .Some(b) && b.height == 0.0
}

test "Drop holds together" { assert sack.try_game<Drop>() == "" }
```

**Where `System_for_fall` comes from.** You write the function `fall` and put `@derive(System)` on it. The derive writes a second function, `System_for_fall`. It takes the world and the context, finds the field for each parameter by its type, and calls `fall`. You never write it, and an editor does not show it. A hook such as `fixed_update` is a list of these calls, and they run from top to bottom.

- The call is `System_for_fall(mut w, mut cx)` when the system changes something in the world. It is `System_for_fall(w, mut cx)` when the system only looks at the world.
- When two fields have the same type, the parameter's name says which one it means.
- Every field of `sack.Ctx` comes the same way: `time: sack.Time`, `input: sack.Input`, `mut rng: sack.Rng`, `mut audio: sack.Audio`, `mut camera: sack.Camera2`, `mut save: sack.Save`, `mut kills: sack.Kills`. `blood show sack.Ctx` lists them. `mut ui: sack.Ui` is for `draw`.

**The last test.** `sack.try_game` plays a minute of the game with random input. It runs it twice, and once more from a snapshot, and says in words what went wrong. Give every game this test. A failing `assert` shows the first 200 characters of a text. `blood test --show-output` shows all of it.

To print in a test, write `let _ = dbg(sack.to_json(b))` and run `blood test --show-output`. That works for a component, a place, a list and an `Option`, and `dbg` alone takes only texts and numbers. `sack.brief(t.world)` is the text of the whole world. Write one `assert` for each fact, because a failed one with `&&` does not say which part was false. A helper returns what it found, and the test asserts on that.

## 2. Look at one entity, and change it

`Store.get` lends you the component. It is a view into the store and not a copy, so you match it. You cannot keep it while you change the store. Copy out what you need. To compare it, as in `coins.get(e) == .Some(Coins { n: 5 })`, the component needs `Eq` among its derives.

<!-- program: views -->
```blood
namespace guide.views

@derive(Copy, sack.Component)
pub struct Coins { pub n: u64 = 0 }

test "look, copy out, change" {
    let ids = sack.Entities.new()
    let coins: sack.Store<Coins> = sack.Store.new()
    let ann = ids.spawn()
    let ben = ids.spawn()
    coins.add(ann, Coins { n: 5 })
    coins.add(ben, Coins {})

    // Look at it.
    assert coins.get(ann) is .Some(c) && c.n == 5

    // Take the number out first. After that line nothing is borrowed, and the store can change.
    let gift = if coins.get(ann) is .Some(c) { c.n } else { 0 }
    coins.edit(ann) { mut c => c.n = 0 }
    coins.edit(ben) { mut c => c.n += gift }
    assert coins.get(ben) is .Some(c) && c.n == 5

    // An entity without the component is no error. `get` says `.None`, and `edit` does nothing.
    coins.remove(ann)
    assert coins.get(ann).is_none() && !coins.has(ann)
    coins.edit(ann) { mut c => c.n = 99 }
    assert coins.len() == 1
}
```

## 3. Bring things in and take them away

A kind is a struct that lists the components a new entity starts with. The world has one `sack.Spawns` queue for each kind. A system adds to the queue, and it asks `sack.Kills` to remove something. Both happen when the running hook returns, so a system never sees half of a change.

<!-- program: spawning -->
```blood
namespace guide.spawning

/// How many steps a spark still glows.
@derive(Copy, sack.Component)
pub struct Glow { pub left: u64 }

@derive(Copy, sack.Component)
pub struct Place { pub x: f32 = 0.0 }

/// A field without a default has to be given.
@derive(sack.Entity)
pub struct Spark { pub glow: Glow, pub place: Place = Place {} }

@derive(sack.World)
pub struct Fire {
    pub ids: sack.Entities = sack.Entities.new()
    pub glow: sack.Store<Glow> = sack.Store.new()
    pub place: sack.Store<Place> = sack.Store.new()
    pub new_sparks: sack.Spawns<Spark> = sack.Spawns.new()
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Fire, mut cx: sack.Ctx) }

/// Throws one spark in each step.
@derive(System)
fn crackle(mut new_sparks: sack.Spawns<Spark>, mut rng: sack.Rng) {
    new_sparks.add(Spark { glow: Glow { left: 3 }, place: Place { x: rng.range(-1.0, 1.0) } })
}

/// Lets every spark glow for a step less, and kills those that are out.
@derive(System)
fn fade(mut glow: sack.Store<Glow>, mut kills: sack.Kills) {
    sack.each(mut glow) { e, mut g =>
        g.left -= 1
        if g.left == 0 { kills.add(e) }
    }
}

impl sack.Game for Fire {
    fn start(mut cx: sack.Ctx) -> Fire { Fire {} }
    fn fixed_update(mut w: Fire, mut cx: sack.Ctx) {
        System_for_crackle(mut w, mut cx)
        System_for_fade(mut w, mut cx)
    }
}

test "as many sparks go out as come in" {
    let t = sack.headless<Fire>()
    t.step(1)
    assert t.world.ids.len() == 1
    t.step(50)
    // A spark arrives after the step that threw it, and fades in the next three.
    assert t.world.ids.len() == 3 && t.world.place.len() == 3
}

test "Fire holds together" { assert sack.try_game<Fire>() == "" }
```

Kinds that share components can share them as a kind. `pub struct Ember { pub base: Spark, pub ash: Ash = Ash {} }` with `@derive(sack.Entity)` has the components of `Spark` and one more.

An id outlives its entity. After the death `ids.alive(e)` is false and `get(e)` is `.None`, also when a new entity has taken the place. What you `add` to a dead entity is dropped at the end of the hook, and `sack.try_game` tells you about it.

## 4. Ask for several components at once

A join visits every entity that has all the components you name. The name says how many stores it takes and how many of them it may change.

| Join | Changes | Reads |
|---|---|---|
| `sack.read`, `read2`, `read3` | nothing | 1 to 3 stores |
| `sack.each`, `each2`, `each3`, `each4` | the first store | the others |
| `sack.both2`, `both3` | the first two | the third |

<!-- program: joins -->
```blood
namespace guide.joins

@derive(Copy, sack.Component)
pub struct Place { pub x: f32 = 0.0 }

@derive(Copy, sack.Component)
pub struct Speed { pub x: f32 = 0.0 }

/// Stuck things do not move, whatever their speed.
@derive(Copy, sack.Component)
pub struct Stuck {}

/// Moves what has a speed and is not stuck.
fn move_all(mut place: sack.Store<Place>, speed: sack.Store<Speed>, stuck: sack.Store<Stuck>) {
    sack.each2(mut place, speed) { e, mut p, s => if !stuck.has(e) { p.x += s.x } }
}

test "only what has a speed and is not stuck moves" {
    let ids = sack.Entities.new()
    let place: sack.Store<Place> = sack.Store.new()
    let speed: sack.Store<Speed> = sack.Store.new()
    let stuck: sack.Store<Stuck> = sack.Store.new()
    let cart = ids.spawn()
    let rock = ids.spawn()
    let boat = ids.spawn()
    for e in [cart, rock, boat] { place.add(e, Place {}) }
    speed.add(cart, Speed { x: 2.0 })
    speed.add(boat, Speed { x: 2.0 })
    stuck.add(boat, Stuck {})

    move_all(mut place, speed, stuck)
    let where: Vec<f32> = []
    sack.read(place) { _, p => where.push(p.x) }
    assert where == [2.0, 0.0, 0.0]
}
```

You cannot add to a store, or remove from it, inside a join over the same store. Collect the ids in a `Vec` and do it after the join, or use a queue as in program 3.

`for t in sack.touching(ids, transform, collider, coin, basket)` finds the pairs that touch: `t.a` has a `Coin` and `t.b` a `Basket`, and both have a `sack.Collider2`. A picture from a file is a component too, `sack.Sprite`. The 2D game that `sack new` writes has sprites, sounds, a score, a record and an end in one place.

A sprite can flash when it is hit: `w.sprite.edit(hero) { mut s => s.paint = .Flash { color: sack.Color.WHITE, much: 1.0 } }`.
Set `paint = .Plain` when the flash ends. `Outline { color, wide }` marks a pickup, `Dissolve { gone, edge }` takes it away,
`Wave { high, long, speed }` makes its rows sway, and `Palette { image, row }` chooses a team's colours from a sheet.
Widths and swings count pixels of the image. Pixel art moves by whole pixels, outlines fit beside a sheet part, and what dissolves stops throwing a shadow.

For lamps in a flat game, set the darkness in `draw`: `cx.scene.ambient = sack.Color.rgb(0.1, 0.12, 0.2)`,
and give walls `casts: true`. `cx.scene.bounce2 = true` lets their colours softly light the next room through a door.
It adds one diffuse bounce. `cx.scene.reflects2` is the reflected share: 0.6 by default, 1.0 for more or 0.3 for less. Leave the bounce off when the direct lamps are enough. [`light2`](../../engine/light2/package.blood)
has the units, limits and measured cost; `sack shot` names this bounce among what it leaves out.

## 6. Put a game together from modules

A module is a package, or a namespace, that owns its components and systems. It holds them in a struct with `@derive(sack.Part)`, and has a system trait of its own that names this part. The game puts the part in its world. The module does not know the game, or any other module.

<!-- program: modules -->
```blood
/// The module: things that get hot. It knows nothing about the game.
namespace guide.modules.heat

@derive(Copy, sack.Component)
pub struct Heat { pub degrees: f32 = 20.0 }

@derive(sack.Part)
pub struct Part { pub heat: sack.Store<Heat> = sack.Store.new() }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Part, mut cx: sack.Ctx) }

/// Everything cools down towards 20 degrees.
@derive(System)
pub fn cool(mut heat: sack.Store<Heat>, time: sack.Time) {
    sack.each(mut heat) { _, mut h => h.degrees += (20.0 - h.degrees) * time.dt }
}

/// The game. It is the only place that names every module.
namespace guide.modules

@derive(Copy, sack.Component)
pub struct Oven { pub on: bool = true }

@derive(sack.Entity)
pub struct OvenKind { pub oven: Oven = Oven {}, pub heat: guide.modules.heat.Heat = guide.modules.heat.Heat {} }

@derive(sack.World)
pub struct Kitchen {
    pub ids: sack.Entities = sack.Entities.new()
    pub heat: guide.modules.heat.Part = guide.modules.heat.Part {}
    pub oven: sack.Store<Oven> = sack.Store.new()
    pub new_ovens: sack.Spawns<OvenKind> = sack.Spawns.new()
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Kitchen, mut cx: sack.Ctx) }

/// The rule that needs both: an oven that is on heats itself. The store is in the part, and the system
/// is handed it all the same.
@derive(System)
fn bake(mut heat: sack.Store<guide.modules.heat.Heat>, oven: sack.Store<Oven>, time: sack.Time) {
    sack.each2(mut heat, oven) { _, mut h, o => if o.on { h.degrees += 100.0 * time.dt } }
}

impl sack.Game for Kitchen {
    fn start(mut cx: sack.Ctx) -> Kitchen {
        let w = Kitchen {}
        w.new_ovens.add(OvenKind {})
        w
    }
    fn fixed_update(mut w: Kitchen, mut cx: sack.Ctx) {
        System_for_bake(mut w, mut cx)
        // A module's system gets its own part.
        guide.modules.heat.System_for_cool(mut w.heat, mut cx)
    }
}

test "an oven gets hot, and the design says who made it so" {
    let t = sack.headless<Kitchen>()
    t.step(120)
    assert t.world.heat.heat.one() is .Some(h) && h.degrees > 80.0
    assert sack.design<Kitchen>().writers("Heat") == ["bake", "cool"]
    sack.despawn(mut t.world, t.world.ids.all()[0])
    assert t.world.heat.heat.is_empty() && t.world.oven.is_empty()
}

test "Kitchen holds together" { assert sack.try_game<Kitchen>() == "" }
```

Most modules move things, and where things are is in the game's world. The game lends it. The module's trait says so between the part and the context, and a system takes it by its type like everything else.

<!-- program: lent -->
```blood
/// The module: a wind that carries what has a sail.
namespace guide.lent.wind

@derive(Copy, sack.Component)
pub struct Sail { pub area: f32 = 1.0 }

@derive(sack.Part)
pub struct Part { pub sail: sack.Store<Sail> = sack.Store.new(), pub speed: f32 = 3.0 }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Part, mut at: sack.Store<sack.Transform2>, mut cx: sack.Ctx) }

@derive(System)
pub fn blow(mut at: sack.Store<sack.Transform2>, sail: sack.Store<Sail>, speed: f32, time: sack.Time) {
    sack.each2(mut at, sail) { _, mut t, s => t.pos.x += speed * s.area * time.dt }
}

/// The game.
namespace guide.lent

@derive(sack.World)
pub struct Bay {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub wind: guide.lent.wind.Part = guide.lent.wind.Part {}
}

impl sack.Game for Bay {
    fn start(mut cx: sack.Ctx) -> Bay {
        let w = Bay {}
        let boat = w.ids.spawn()
        w.transform.add(boat, sack.Transform2 {})
        w.wind.sail.add(boat, guide.lent.wind.Sail { area: 2.0 })
        w
    }
    fn fixed_update(mut w: Bay, mut cx: sack.Ctx) { guide.lent.wind.System_for_blow(w.wind, mut w.transform, mut cx) }
}

test "the wind carries a boat with a sail" {
    let t = sack.headless<Bay>()
    t.step(60)
    assert t.world.transform.one() is .Some(x) && (x.pos.x - 6.0).abs() < 0.001
}

test "Bay holds together" { assert sack.try_game<Bay>() == "" }
```

A value that the system only reads is passed without `mut`, as `w.wind` is here. A module may also give the game one function that runs all its systems, as `phys2.step(mut w.phys, mut w.transform, mut cx)` does.

`sack.design<Kitchen>().table()` prints every component and every system with what it reads and writes. `sack design` does it for the game of a project.

Most games need no thought about threads. One with a thousand bodies or more moves its physics out of `fixed_update` into `heavy_update`, which runs right after it in the same step. There it says with `heavy(mut w)` where the large work of its modules belongs: between `phys3.begin_step` and `phys3.end_step`. What has to come after the physics in the same step goes behind `end_step`. In a window all threads then do the work together, and `main` stays the same. A test does it on one thread and ends in the same state. The doc comment of `sack.Game.heavy_update` shows the three lines. This test checks that the threads change nothing:

```
test "MyGame is the same on threads" {
    provide { std.tasks.PoolTasks } { assert sack.same_on_threads<MyGame>() == "" }
}
```

It starts threads, so `package.blood` has to allow that for tests, with the line `test_caps: [.Scheduler]`. A game that `sack new` made allows it already.

Work that takes longer than a frame goes to the background as a `sack.Job`: digging a cave, finding a long way. The game sends it and says after how many seconds it wants it back. Until then a thread works on it, and the game plays on. It comes back in the same step on every computer, and in a test without threads too.

In `examples/caves` a bat flies through a cave while the next one is dug. Space digs in the background. Enter does the same work in the middle of a step, and there the bat stands still. `blood run --release caves.cli.main` in the repository of the engine opens it.

<!-- file: examples/caves/caves.blood -->
```blood
/// A bat flies through a cave, and the next cave is dug while it flies. Space digs in the background. Enter digs the same cave in the
/// middle of a step, and there the bat stands still.
///
/// A winding cave is rare. So a dig tries many caves, and keeps the one with the longest way from the left to the right.
namespace caves

/// How many cells a cave is wide and high, and how large a cell is.
pub const WIDE: u64 = 64
pub const HIGH: u64 = 36
pub const CELL: f32 = 20.0

/// One dig. It has all that it needs, and sees nothing else: no world and no `cx`. Chance comes along as a seed.
@derive(sack.Dump)
pub struct Dig {
    pub seed: u64
    pub tries: u64 = 1000
    /// The best cave so far, row by row, and how many cells its way has.
    pub rock: Vec<bool> = []
    pub way: u64 = 0
}

impl sack.Job for Dig {
    fn run(mut d: Dig) {
        let rng = sack.Rng.seeded(d.seed)
        for _ in 0..d.tries {
            let rock = some_cave(mut rng)
            let way = way_through(rock)
            if way > d.way || d.rock.is_empty() {
                d.rock = rock
                d.way = way
            }
        }
    }
}

/// The cave of now, and the step in which the bat came into it.
@derive(sack.Dump)
pub struct Cave { pub rock: Vec<bool> = [], pub way: u64 = 0, pub since: u64 = 0 }

@derive(sack.Dump)
pub struct Bat { pub pos: math.Vec2 = math.Vec2.ZERO }

@derive(sack.World)
pub struct Caves {
    pub ids: sack.Entities = sack.Entities.new()
    pub digs: sack.Jobs<Dig> = sack.Jobs.new()
    pub cave: Cave = Cave {}
    pub bat: Bat = Bat {}
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Caves, mut cx: sack.Ctx) }

@derive(System)
fn fly(mut bat: Bat, input: sack.Input, time: sack.Time) { bat.pos = bat.pos.add(input.move_dir().scale(300.0 * time.dt)) }

@derive(System)
fn dig(mut digs: sack.Jobs<Dig>, mut cave: Cave, input: sack.Input, time: sack.Time) {
    let next = Dig { seed: time.tick }
    if input.pressed(.Space) { digs.send(next.clone(), time, seconds: 1.0) }
    if input.pressed(.Enter) {
        next.run()
        cave = Cave { rock: next.rock, way: next.way, since: time.tick }
    }
    // Call `back` in each step, in the hook that sends.
    for d in move digs.back(time) { cave = Cave { rock: d.rock, way: d.way, since: time.tick } }
}

@derive(System)
fn draw(cave: Cave, bat: Bat, digs: sack.Jobs<Dig>, mut scene: sack.Scene) {
    let corner = math.Vec2.new(WIDE.to_f32() - 1.0, HIGH.to_f32() - 1.0).scale(CELL * -0.5)
    for i in 0..cave.rock.len() {
        if !cave.rock[i] { continue }
        let at = corner.add(math.Vec2.new((i % WIDE).to_f32(), (i / WIDE).to_f32()).scale(CELL))
        scene.shape(sack.Shape2.rect(at, CELL, CELL), color: sack.Color.rgb(0.35, 0.3, 0.4))
    }
    scene.shape(sack.Shape2.circle(bat.pos, 8.0), color: sack.Color.WHITE)
    scene.ui.text(if digs.is_empty() { "Space digs in the background, Enter in a step" } else { "digging" }, at: .TopLeft)
}

impl sack.Game for Caves {
    fn start(mut cx: sack.Ctx) -> Caves {
        let first = Dig { seed: 1, tries: 20 }
        first.run()
        Caves { cave: Cave { rock: first.rock, way: first.way } }
    }
    fn fixed_update(mut w: Caves, mut cx: sack.Ctx) {
        System_for_fly(mut w, mut cx)
        System_for_dig(mut w, mut cx)
    }
    fn draw(w: Caves, mut cx: sack.Ctx) { System_for_draw(w, mut cx) }
}

/// A cave by chance. Three times, rock stays or grows where there is much of it around, and goes elsewhere.
fn some_cave(mut rng: sack.Rng) -> Vec<bool> {
    let rock = [rng.chance(0.45) for _ in 0..WIDE * HIGH]
    for _ in 0..3 { rock = [rock_around(rock, i) > 4 for i in 0..WIDE * HIGH] }
    rock
}

/// How many of the nine cells around cell `i` are rock. Beyond the edge there is nothing but rock.
fn rock_around(rock: [bool], i: u64) -> u64 {
    let (x, y) = (i % WIDE, i / WIDE)
    let n: u64 = 0
    for v in y..y + 3 { for u in x..x + 3 {
        if u == 0 || v == 0 || u > WIDE || v > HIGH || rock[(v - 1) * WIDE + u - 1] { n += 1 }
    } }
    n
}

/// How many cells the shortest way from the left edge to the right one has, or 0 when there is none.
fn way_through(rock: [bool]) -> u64 {
    let far = Vec.filled<u64>(rock.len(), 0)
    let reached: Vec<u64> = [y * WIDE for y in 0..HIGH if !rock[y * WIDE]]
    for i in reached { far[i] = 1 }
    let k: u64 = 0
    while k < reached.len() {
        let i = reached[k]
        k += 1
        if i % WIDE == WIDE - 1 { return far[i] }
        for to in beside(i) {
            if rock[to] || far[to] > 0 { continue }
            far[to] = far[i] + 1
            reached.push(to)
        }
    }
    0
}

/// The cells to the left and right of cell `i`, below and above it.
fn beside(i: u64) -> Vec<u64> {
    let out: Vec<u64> = []
    if i % WIDE > 0 { out.push(i - 1) }
    if i % WIDE + 1 < WIDE { out.push(i + 1) }
    if i >= WIDE { out.push(i - WIDE) }
    if i + WIDE < WIDE * HIGH { out.push(i + WIDE) }
    out
}
```

A test beside it plays one recording twice, with all threads and with one, and both runs end in the same state.

When the job is not done in time, the frame waits for it, and the terminal says so when that takes long. So ask for twice the time that it needs on your computer. In `update` the seconds go on while the game is paused.

### Engine systems

Engine systems take `mut cx` first, then the stores and resources that the call needs.
They read the step time and picture from it and keep their usual system records for
the inspector, order checks and profiler. For example,
`sack.move3(mut cx, mut w.transform, w.velocity)` moves the 3D entities, and
`sack.draw_meshes(mut cx, w.transform, w.mesh)` draws them.

For a shape made from several models, `cx.scene.at(place) { mut local => local.model(sack.BOX, sack.Transform3 {}) }` makes its positions local to one `Transform3`. Frames nest and carry rotation and uniform scale. Per-model `stretch` stays along the model's own axes; nonuniform parent scale is not a `Transform3`. Models, lights and 3D effect primitives follow the frame, while the camera, sky, UI and 2D draws keep their own coordinates. No frame state or extra work is added to ordinary drawing.

The module helpers such as `fx.step3` and `cine.step3` already run their systems in
order. Call an individual system when writing that order yourself. Each call below
takes `mut cx` first; its written signature is in [the API](../api.md).

| Call | When to use it |
|---|---|
| `sack.move2(mut cx, ..)` | 2D velocity moves transforms in `fixed_update`. |
| `sack.move3(mut cx, ..)` | 3D velocity moves transforms in `fixed_update`. |
| `sack.carry2(mut cx, ..)` | 2D children follow their parents after those parents move. |
| `sack.carry3(mut cx, ..)` | 3D children follow their parents after those parents move. |
| `sack.draw_sprites(mut cx, ..)` | Entities with a 2D transform and sprite appear in `draw`. |
| `sack.draw_meshes(mut cx, ..)` | Entities with a 3D transform and mesh appear in `draw`. |
| `sack.draw_lights(mut cx, ..)` | Entity lights illuminate a 3D picture in `draw`. |
| `sack.draw_lights2(mut cx, ..)` | Entity lights illuminate a flat picture in `draw`. |
| `sack.look_through(mut cx, ..)` | The first `Camera3` of each player chooses their view in `draw`. |
| `anim.carry(mut cx, ..)` | Animation travel moves transforms after animation; physics games move bodies instead. |
| `anim.trail(mut cx, ..)` | Loose bones follow world movement, last before animation skinning. |
| `cine.film2(mut cx, ..)` | 2D camera components advance and choose the live camera. |
| `cine.film3(mut cx, ..)` | 3D camera components advance, change shots and request wall tests. |
| `cine.fade_meshes(mut cx, ..)` | Meshes between a cinematic camera and its subject fade after visibility settles. |
| `fx.follow2(mut cx, ..)` | 2D entity effects follow transforms after entities move. |
| `fx.follow3(mut cx, ..)` | 3D entity effects follow transforms after entities move. |
| `fx.simulate(mut cx, ..)` | Particles advance after their emitters move. |
| `fx.draw_discs(mut cx, ..)` | CPU particles appear as flat discs in `draw`. |
| `fx.draw_glows(mut cx, ..)` | Particle lights enter the picture in `draw`. |
| `nav.place_flat(mut cx, ..)` | Navigation walkers write 2D transforms after `nav.step`. |
| `nav.place_solid(mut cx, ..)` | Navigation walkers write 3D transforms after `nav.step`. |
| `clusters.follow(mut cx, ..)` | Shown cluster models follow world transforms before cluster selection. |

## 7. Say that something happened, and change the screen

A system sends an event through a `sack.Events` field. Every hook sees each event once, after the hook that sent it. A `sack.State` field says which screen the game is in, and three gates in a hook run systems by it.

<!-- program: events -->
```blood
namespace guide.events

@derive(Copy, Eq, sack.Dump)
pub enum Screen { Play, Won }

@derive(Copy, sack.Dump)
pub struct Scored { pub points: u64 }

@derive(sack.World)
pub struct Match {
    pub ids: sack.Entities = sack.Entities.new()
    pub scored: sack.Events<Scored> = sack.Events.new()
    pub screen: sack.State<Screen> = sack.State.new(.Play)
    pub points: u64 = 0
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Match, mut cx: sack.Ctx) }

/// Takes the events by `mut`, so it sends.
@derive(System)
fn shoot(mut scored: sack.Events<Scored>, input: sack.Input) { if input.pressed(.Space) { scored.send(Scored { points: 2 }) } }

/// Takes them without `mut`, so it listens.
@derive(System)
fn count(scored: sack.Events<Scored>, mut points: u64, mut screen: sack.State<Screen>) {
    for s in scored.read() { points += s.points }
    if points >= 4 { screen.set(.Won) }
}

@derive(System)
fn cheer(mut audio: sack.Audio) { audio.play(sack.Sound { path: "cheer.wav" }) }

impl sack.Game for Match {
    fn start(mut cx: sack.Ctx) -> Match { Match {} }
    fn fixed_update(mut w: Match, mut cx: sack.Ctx) {
        if cx.run.while_in(w.screen, .Play) {
            System_for_shoot(mut w, mut cx)
            System_for_count(mut w, mut cx)
        }
        if cx.run.on_enter(w.screen, .Won) { System_for_cheer(w, mut cx) }
    }
}

test "two goals win, with one cheer" {
    let t = sack.headless<Match>()
    for _ in 0..2 {
        t.tap(.Space)
        t.step(2)
    }
    assert t.world.points == 4 && t.world.screen.now() == Screen.Won
    t.step(10)
    assert t.heard(sack.Sound { path: "cheer.wav" }) == 1
}

test "Match holds together" { assert sack.try_game<Match>() == "" }
```

Use `cx.run.when(condition)` for any other condition. The design table lists what is behind a gate and what is behind its `else`. A system behind a plain `if` runs just as well, but the table may not list it. `sack.try_game` tells you when that happens.

To start over, write `w = fresh(mut cx)` in `update`, where `fresh` is the function that `start` calls too. The menu and the mixer of a game should stay. Take them out of the old world first: `let ui = std.mem.replace(mut w.ui, gui.Ui.new())`, and put them into the new one.

## 8. Hang one thing on another

`sack.Links` knows which entity hangs on which. The child moves with its parent, and dies with it.

<!-- program: links -->
```blood
namespace guide.links

@derive(sack.World)
pub struct Crane {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub velocity: sack.Store<sack.Velocity2> = sack.Store.new()
    pub offset: sack.Store<sack.Offset2> = sack.Store.new()
    pub links: sack.Links = sack.Links.new()
}

impl sack.Game for Crane {
    fn start(mut cx: sack.Ctx) -> Crane {
        let w = Crane {}
        let arm = w.ids.spawn()
        w.transform.add(arm, sack.Transform2 {})
        w.velocity.add(arm, sack.Velocity2 { linear: math.Vec2.new(60.0, 0.0) })
        let hook = w.ids.spawn()
        w.transform.add(hook, sack.Transform2 {})
        w.offset.add(hook, sack.Offset2 { pos: math.Vec2.new(0.0, -5.0) })
        let _ = w.links.attach(hook, arm)
        w
    }
    fn fixed_update(mut w: Crane, mut cx: sack.Ctx) {
        // The engine's own systems take their stores one by one. First the parents move, then the children.
        sack.move2(mut cx, mut w.transform, w.velocity)
        sack.carry2(mut cx, mut w.transform, w.offset, w.links)
    }
}

test "the hook follows the arm, cannot carry it, and goes with it" {
    let t = sack.headless<Crane>()
    let arm = t.world.velocity.entities()[0]
    let hook = t.world.links.children(arm)[0]
    t.step(3)
    assert t.world.transform.get(hook) is .Some(p) && p.pos.distance(math.Vec2.new(3.0, -5.0)) < 0.001
    // A circle is refused.
    assert !t.world.links.attach(arm, hook)
    sack.despawn(mut t.world, arm)
    assert !t.world.ids.alive(hook) && t.world.transform.is_empty()
}
```

What a queue brings can hang too: `w.new_heroes.spawn(mut w.ids, kind)` is `add`, and gives the id at once.

## The package beside the source

A package has a file `package.blood` beside its source.

```
Package {
    name: "guide"
    caps: []
    deps: [Dep { name: "sack" }, Dep { name: "math", source: .Blood }]
}
```

`caps: []` says that the package cannot reach files, the network or the clock. A game does not need them.

## An enemy that chases

For a direct chase in 2D, add `nav`. `nav.seek(at, target, speed)` returns a velocity; it does not move anything by itself. Set that velocity in the fixed step, then call `sack.move2`. This small game stops within five centimetres of its target. It does not avoid walls; `nav.Walker.go` and the navigation mesh are for paths around obstacles.

<!-- program: chasing -->
```blood
namespace guide.chasing

@derive(sack.World)
pub struct Hunt {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub velocity: sack.Store<sack.Velocity2> = sack.Store.new()
    pub target: math.Vec2 = math.Vec2 { x: 2.0, y: 0.0 }
}

impl sack.Game for Hunt {
    fn start(mut cx: sack.Ctx) -> Hunt {
        cx.camera.fit(math.Vec2.new(12.0, 7.0))
        let w = Hunt {}
        let enemy = w.ids.spawn()
        w.transform.add(enemy, sack.Transform2.at(math.Vec2.new(-2.0, 0.0)))
        w.velocity.add(enemy, sack.Velocity2 {})
        w
    }
    fn fixed_update(mut w: Hunt, mut cx: sack.Ctx) {
        let target = w.target
        sack.each2(mut w.velocity, w.transform) { _, mut v, at =>
            v.linear = if at.pos.distance(target) > 0.05 { nav.seek(at.pos, target, 2.0) } else { math.Vec2.ZERO }
        }
        sack.move2(mut cx, mut w.transform, w.velocity)
    }
    fn draw(w: Hunt, mut cx: sack.Ctx) {
        cx.scene.shape(sack.Shape2.circle(w.target, 0.2), color: sack.Color.YELLOW)
        sack.read(w.transform) { _, at => cx.scene.shape(sack.Shape2.circle(at.pos, 0.3), color: sack.Color.ORANGE) }
    }
}

test "the enemy approaches its target and stops beside it" {
    let t = sack.headless<Hunt>()
    t.step(60)
    assert t.world.transform.one() is .Some(at) && at.pos.distance(t.world.target) < 2.1
    t.step(180)
    assert t.world.transform.one() is .Some(at) && at.pos.distance(t.world.target) <= 0.05
    assert t.world.velocity.one() is .Some(v) && v.linear == math.Vec2.ZERO
    assert t.scene.draws2.len() == 2
}

test "Hunt holds together" { assert sack.try_game<Hunt>() == "" }
```

## Slow motion and a hit stop

`cx.time.slow(0.0, 0.08)` holds the whole game still for an instant when a blow lands, and `cx.time.slow(0.2, 1.5)` lets a last enemy fall slowly. Both count real seconds and end by themselves. `cx.time.speed = 0.5` stays until you set it again. Steps of `fixed_update` come less often, and the pictures between them stay smooth, so physics, effects, animation and timers follow without a word. Menus and sounds keep their own pace.

<!-- program: slow_motion -->
```blood
namespace guide.slow_motion

@derive(sack.World)
pub struct Blow {
    pub ids: sack.Entities = sack.Entities.new()
    pub x: f32 = 0.0
}

impl sack.Game for Blow {
    fn start(mut cx: sack.Ctx) -> Blow {
        cx.camera.fit(math.Vec2.new(16.0, 9.0))
        Blow {}
    }
    fn fixed_update(mut w: Blow, mut cx: sack.Ctx) {
        w.x += 2.0 * cx.time.dt
        if cx.input.pressed(.Space) { cx.time.slow(0.0, 0.08) }
    }
    fn draw(w: Blow, mut cx: sack.Ctx) { cx.scene.shape(sack.Shape2.circle(math.Vec2.new(w.x, 0.0), 0.5), color: sack.Color.ORANGE) }
}

test "a blow holds everything for an instant, and then it goes on" {
    let t = sack.headless<Blow>()
    t.step(10)
    t.tap(.Space)
    t.step(1)
    let held = t.world.x
    t.step(4)
    assert t.world.x == held
    t.step(10)
    assert t.world.x > held
}

test "Blow holds together" { assert sack.try_game<Blow>() == "" }
```

## Patrol a route

<!-- find: enemy patrol, repeated route, waypoints. -->

`sack add nav` brings the steering functions. Keep the next waypoint in the enemy's component. Call this in `fixed_update`, put the returned wish in its velocity, and let movement or physics move it. This direct route needs clear ground; a route around walls uses `nav.Walker.go` and the navigation systems instead.

<!-- program: patrol_route -->
```blood
namespace guide.patrol_route

fn patrol(at: math.Vec2, points: [math.Vec2], mut next: u64) -> math.Vec2 {
    if points.is_empty() { return math.Vec2.ZERO }
    if at.distance(points[next % points.len()]) < 0.2 { next = (next + 1) % points.len() }
    nav.seek(at, points[next % points.len()], 3.0)
}

test "the route advances and wraps without a separate timer" {
    let next: u64 = 0
    assert patrol(math.Vec2.ZERO, [math.Vec2.ZERO, math.Vec2.X], mut next).x > 0.0 && next == 1
    assert patrol(math.Vec2.X, [math.Vec2.ZERO, math.Vec2.X], mut next).x < 0.0 && next == 0
    assert patrol(math.Vec2.ZERO, [], mut next) == math.Vec2.ZERO
}
```

## Shoot a bullet

<!-- find: shoot a bullet, fire a projectile, spawn ammunition. -->

A bullet is an ordinary entity. Put `sack.Spawns<Bullet>` and stores for its components in your world. Queue it when the action is pressed, then call `sack.move2` in `fixed_update`. Draw the bullet as a shape or give it a sprite; add a collider and your game's damage rule when it needs to hit things.

<!-- program: shoot_bullet -->
```blood
namespace guide.shoot_bullet

@derive(sack.Entity)
pub struct Bullet { pub transform: sack.Transform2, pub velocity: sack.Velocity2 }

fn shoot(mut shots: sack.Spawns<Bullet>, at: math.Vec2, aim: math.Vec2) {
    let velocity = sack.Velocity2 { linear: aim.normalize_or_zero().scale(10.0) }
    shots.add(Bullet { transform: sack.Transform2.at(at), velocity })
}

test "pressing fire queues one ordinary moving entity" {
    let shots: sack.Spawns<Bullet> = sack.Spawns.new()
    shoot(mut shots, math.Vec2.ZERO, math.Vec2.X)
    assert shots.len() == 1
}
```

## What next

[Back to the first hour](../guide.md), or continue with [Levels and tile rooms](levels.md).
