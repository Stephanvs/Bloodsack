# How to write a game

This guide is for a person or a coding agent who has never seen Blood or Bloodsack. It has short programs, one for each thing that a game needs. Each one is complete: put it in a file such as `first_tests.blood`, run `blood check` and `blood test`, and change it. In a real game only the tests go in a file with `_tests` in its name. In the engine's repository a script takes the programs out of this page and runs them, so they work: `python3 docs/guide.py`.

[`api.md`](api.md) has a table of all packages and lists the public types and functions of each. `blood show sack.Sprite` prints one with its comment, also in your own game. In the engine's repository, [`examples/town`](https://github.com/Stephanvs/Bloodsack/tree/main/examples/town) is a game of forty components from three modules.

## From nothing to a running game

In the root of the engine's repository:

```sh
blood run sack_tool.main -- new ../my_game
cd ../my_game
blood run sack_tool.main -- run
blood run sack_tool.main -- check
```

A hyphenated destination works too: `sack new my-game` makes the folder `my-game`, derives the package name `my_game` and says so. Uppercase names such as `My-Game` are refused.

That is a small game with a picture, a sound and tests, and with a copy of the engine and of this guide beside it. `new ../my_game --3d` makes one in 3D. `run` opens it in a window on Windows and Linux. On Linux, build SDL once as [the Linux guide](linux.md) describes. On a build server or without a graphics card, `shot` saves a picture: see [below](#see-a-game-without-a-window). `check` says whether it is in order: it compiles, its tests pass, no hook reads a clock, and a hook calls every system. `blood build sack_tool.main -o sack` makes a program of the tool, and then the last line is `sack check`.

The first native build also compiles the engine and its drawing programs; later builds reuse the compiler's cache. On a 16-core, 32-thread computer, the first cold build of a full 3D game with terrain, water, dynamic light and atmosphere took under a minute beside other work. Another computer can take longer. During a long build, check or test, `sack` names the task and its elapsed time every ten seconds on stderr, then reports how it ended. `build/sack-progress.log` keeps those lines and the exact commands. Steps under ten seconds add no progress output or log. A log that cannot be written is named on stderr and does not stop the build. `sack run` announces when the game starts and stays quiet while you play.

The first command that needs Blood packages fetches the versions in `package.lock` when they are missing. Long fetches use the same progress output and log. If fetching fails, its message names `blood pkg fetch`: run it in the project after correcting the reported problem, then retry the command.

The final folder name becomes the game's package name, with hyphens changed to `_`. Use lowercase letters, digits, `_` and hyphens, starting with a letter, such as `my-game` or `pong2`. Engine package names such as `sack` and `math` are reserved. Parent folders may have other names. `sack new --help` (or `-h`) shows the rule and creates no files.

From another folder, `sack run path/to/my-game` accepts the project root made by `sack new`. Relative asset paths, recordings and build output belong to that project; `sack run examples/hopper` still accepts a package folder in the current workspace.

**Your own game goes into the first part of `game/game.blood`:** what there is into `World`, what happens into `fixed_update`, and what it looks like into `draw`. The title, the loading page, the pause, the settings and the end are there from the first minute. They are in the function `show_pages` at the bottom, and [`engine/pages/package.blood`](../engine/pages/package.blood) says how to change them.

If you replace the starter game, replace its `game/game_tests.blood` too: those tests name the starter's components and rules. Keep tests for the game you actually made, including `sack.try_game`.

**The time of the game stands still on every page, before the first fixed step too.** A world with `pages.Front` opens with a hold that `front.show` gives back when Play begins; no guard is needed in `fixed_update`. If nobody shows that field, `problems()` names it after a second and says to call `show` in `update`. So a run that nobody plays shows the title: `sack run --offscreen --frames 120 --png shot.png`. The file `play.txt` is a recording that presses Play, and `sack run --offscreen --replay play.txt --png shot.png` shows the game. New page recordings include `opening 1`; recordings from the earlier opening order are refused by name and must be recorded again. Games without pages keep their order and recordings.

**In a browser**, `sack build --web` makes `build/web/my_game`. Serve that whole folder with a static server over HTTPS, or HTTP on localhost for testing. Modules (`.mjs`) need `text/javascript` (or `application/javascript`); `.wasm` needs `application/wasm`. A server that sends modules as `text/plain` cannot start the game. With Python installed, this command explicitly sets both types, including on Windows:

```sh
cd build/web/my_game
python -c "from http.server import SimpleHTTPRequestHandler as H, test; H.extensions_map.update({'.mjs':'text/javascript','.wasm':'application/wasm'}); test(H,port=8000,bind='127.0.0.1')"
```

Open `http://localhost:8000/`. Keep the server running while you play; Ctrl+C stops it. A missing or refused module now shows what to check on the page. A startup that has not finished after five seconds names the files or graphics it is waiting for.

Browser games load the same glTF and GLB model files as the desktop. Keep their buffers and images in the served asset folder; relative references can move between its subfolders, but cannot leave it or name another host. Loading waits for their files and programs, and graphics recovery brings them back. A missing or broken model names its path. [The model proof](design/trials/browser-models.md) covers animated skinning, ordinary file models and device loss.

`air.Outdoors(air.Options { tier: .Low })` also works in a browser. Name it explicitly in the game's `provide` list, with literal options; a plain starter does not add it. The game first shows the ordinary sky while its atmosphere tables and shaders prepare, then switches to the full sky, clouds and fog with fresh history. This works with core WebGPU limits: eight storage buffers, four writable textures, 32 colour bytes per sample and no optional features. The first browser delivery could instead stop on an unfilterable cloud-shadow map; that format is corrected. Below two writable textures or six storage buffers per shader stage, it keeps the ordinary sky and names its plain-sky fallback; volumetric fog and clouds are off. [The browser sky example](../examples/web_air/README.md) and [its measurements and device limits](design/research/outdoors-browser.md) show the same game path used on desktop.

On a touch screen the browser shows only the controls the game uses. The web build follows input calls to find left and right sticks, including generated systems, and prints its choice. Page actions get up to four round buttons, with their current bindings and translated action names. A name stays on one line: its letters shrink first, then a long name uses its initials. A keyboard, mouse or gamepad hides these controls. Set `cx.window.touch.left = .Some(true)` or `right` to override a detected stick. Set `cx.window.touch.enabled = false` to draw controls yourself; a `pages.Look` can also give `touch: .Some(sack.TouchControls { enabled: false })`. During play a game with pages shows its own Pause; Game menu appears on its title and paused pages. A game without pages has a small round menu sign inside the safe area. Game menu offers scene detail without making text blurry. Automatic draws a smaller 3D scene and caps near sun-shadow maps at 1024 pixels on a small touch display. Balanced and Save power use the same shadow cap; Full resolution restores the normal map size. Text and menus still use every canvas pixel. The game canvas stays inside the phone's safe area and follows the space above its keyboard.

A live 3D window narrower than 16:9 widens the view, up to 100 degrees vertically. The starter moves its board camera back to keep the yard and falling stars visible. Set `scene.eye.frame_aspect = 0.0` to keep a fixed vertical view, or change `frame_limit` to choose another ceiling. The same fields exist on `sack.Camera3`. The rule uses the whole window; split panes on a wide screen, explicit offscreen cameras and square `sack shot` pictures retain their view. The 2D starter's `Camera2.fit` already keeps its full play area visible upright.

Putting the tab away pauses it and stops sound. Returning offers Back to game; touch it to continue with sound. The browser checkpoints when it is put away, when play pauses, and when the game writes a save. It does not interrupt ordinary play with a periodic snapshot. Reloading the same build can continue the last checkpoint. Runs use raw bytes in a separate IndexedDB database for each game and address: at most 2 MiB for a run and 2 MiB of stored text for scores and settings. They do not consume the shared localStorage allowance; only small scene-detail preferences use it. Storage can still be evicted or refused by the browser. Game menu also has Save current run. Keep browser storage enabled; an update to the game, cleared storage or a storage refusal can prevent continuation, and the menu says so. Export save keeps the game's own saved scores and settings. Keep screen awake during play is optional and depends on the browser.

A game needs no setting of its own for the small graphics chip of a phone. The picture is drawn in smaller steps there and looks the same. Only `light.Dynamic` uses basic light when the device lets a shader write to fewer than six textures, and says once that bounced light and soft lamp shadows are off. Images that are compressed in a BC format do not work on phones, so use ordinary image files. Write `?test-device=baseline` after the address of a game to see it on such a device. This was tried in Edge on a computer, with its limits turned down, and not on a real phone: [the phone trial](design/trials/phone-web.md) has the limits and [the results](design/trials/phone-results.md) what was seen.

| When | What to type |
|---|---|
| To begin | `sack new FOLDER`, `sack run`, `sack check`, `sack add phys3` |
| Something is wrong | `sack run --inspect`, `sack profile`, `sack design` |
| To see it without a window | `sack shot`, `sack shot --replay play.txt` |
| To repeat a run | `sack run --record FILE`, `sack run --replay FILE` |
| To give it away | `sack pack`, on Windows or Linux |
| To look something up | `blood map --sig engine/phys3`, `blood show sack.Store.edit` |

[`tools/sack/README.md`](../tools/sack/README.md) says more about each. The programs below need none of that. They show one thing at a time, and run as tests.

## What you need

A package has a file `package.blood` beside its source.

```
Package {
    name: "guide"
    caps: []
    deps: [Dep { name: "sack" }, Dep { name: "math", source: .Blood }]
}
```

`caps: []` says that the package cannot reach files, the network or the clock. A game does not need them.

Seven rules of Blood are enough to begin.

- There are no imports. You write the full name, such as `sack.Store`.
- `let` makes a variable, and you may change it. A line has no semicolon.
- A parameter `x: T` is only looked at. `mut x: T` may be changed, and the call says so too: `f(mut x)`.
- `.Some(x)` and `.None` are the two cases of an `Option`. `if o is .Some(x) { .. }` looks inside.
- A block after a call is a function that the call runs: `sack.read(store) { e, x => .. }`.
- A number needs a type. `let n: u64 = 0` has one, and so has `0.5` in a field of type `f32`.
- A label names a field of the struct that is the last parameter, and never a parameter. Right: `scene.shape(s, color: c)` and `sack.pixels(48.0)`. Wrong: `sack.pixels(per_metre: 48.0)`. `color:` alone does not stand for `color: color`. [`api.md`](api.md) shows such a struct as `how: ShapeStyle`.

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
It adds one diffuse bounce. `cx.scene.reflects2` is the reflected share: 0.6 by default, 1.0 for more or 0.3 for less. Leave the bounce off when the direct lamps are enough. [`light2`](../engine/light2/package.blood)
has the units, limits and measured cost; `sack shot` names this bounce among what it leaves out.

## 5. Keys, a pause and what is on the screen

`fixed_update` always covers 1/60 of a second, and stops during a pause. `update` runs once for each picture, also during a pause. `draw` gets the world to look at only.

A display may show 144 pictures in the time of 60 steps. So the picture shows everything that has a transform on its way from one step to the next, and it moves evenly on every display. The same goes for `cx.camera` and for what the packages draw:

| Hook | What it finds in a transform and in `cx.camera` | What belongs there |
|---|---|---|
| `fixed_update` | Where things are | All that decides the game: moving, walls, hits, falling out of the world |
| `update`, `late_update`, `draw` | Where the picture shows them, up to one step behind | Menus, a camera that follows somebody or turns with the mouse, a name over a head. A physics space has the true places here too, so ask it in `fixed_update` |

A place that your game keeps itself, in a resource or in a component of its own, stays where the step has put it. So it shakes against the camera. Put it into a transform, or draw it on its way with two lines: `w.was = w.at` in `fixed_update` before it moves, and `let at = w.was.lerp(w.at, cx.time.share)` in `draw`.

What `update` writes to a place counts, exactly, and the next step starts from it. So `t.pos = SPAWN` there works. Do not move a thing a little in both hooks. What `update` writes takes the place of the rest of the step's way, and the thing goes too slowly. `sack run` prints a line when that happens. To stop a thing where the player sees it, keep the place and write it in the next `fixed_update`. A thing that jumps, such as through a portal, does not slide. Neither does a floor that scrolls by one tile and begins anew, if it goes less than half a tile in a step. A faster one looks like a thing that goes to and fro. A pixel game that should move in whole steps sets `cx.window.smooth = false` in `start`.

<!-- program: input -->
```blood
namespace guide.input

/// A value that the world has once is a resource. It derives `sack.Dump`.
@derive(sack.Dump)
pub struct Walker { pub x: f32 = 0.0, pub jumps: u64 = 0 }

@derive(sack.World)
pub struct Walk { pub ids: sack.Entities = sack.Entities.new(), pub walker: Walker = Walker {} }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Walk, mut cx: sack.Ctx) }

/// `held` is true as long as the key is down, and `pressed` is true once for each press.
@derive(System)
fn walk(mut walker: Walker, input: sack.Input, time: sack.Time) {
    walker.x += input.move_side() * 60.0 * time.dt
    if input.pressed(.Space) { walker.jumps += 1 }
}

@derive(System)
fn pause(mut time: sack.Time, input: sack.Input) { if input.pressed(.Escape) { time.paused = !time.paused } }

@derive(System)
fn show(mut ui: sack.Ui, walker: Walker, time: sack.Time) {
    ui.text("Jumps ${walker.jumps}")
    if time.paused { ui.text("Paused", at: .Center) }
}

impl sack.Game for Walk {
    fn start(mut cx: sack.Ctx) -> Walk { Walk {} }
    fn fixed_update(mut w: Walk, mut cx: sack.Ctx) { System_for_walk(mut w, mut cx) }
    fn update(mut w: Walk, mut cx: sack.Ctx) { System_for_pause(w, mut cx) }
    fn draw(w: Walk, mut cx: sack.Ctx) { System_for_show(w, mut cx) }
}

test "a script of keys plays the game" {
    let t = sack.headless<Walk>()
    t.hold(.D)
    t.tap(.Space)
    t.step(10)
    assert (t.world.walker.x - 10.0).abs() < 0.001 && t.scene.shows("Jumps 1")

    // `update` comes after `fixed_update`, so the pause begins with the next step.
    t.tap(.Escape)
    t.step(1)
    let there = t.world.walker.x
    t.step(30)
    assert t.world.walker.x == there && t.scene.shows("Paused")
}

test "Walk holds together" { assert sack.try_game<Walk>() == "" }
```

Buttons are `.A`, `.Digit1`, `.ArrowLeft`, `.MouseLeft` and `.PadSouth`. `blood show sack.Button` lists all.

### Buttons, a dialog and a slider

`sack.Ui` writes lines of text, and no more. For buttons, dialogs and settings there is `gui.Ui` in the package `gui`. `sack add gui` brings it into a game of your own and says what to write. The screen is a function that runs for every picture: it looks at what the game knows, and builds the widgets. Each widget sends a value of your own enum, and `update` answers it. Mouse, touch, keys and gamepad all work with that.

<!-- program: buttons -->
```blood
namespace guide.buttons

/// What a player can ask for.
@derive(Copy)
enum Ask { Open(bool), Buy, Volume(f32) }

@derive(sack.Dump)
pub struct Shop { pub open: bool = false, pub coins: u64 = 30, pub apples: u64 = 0, pub volume: f32 = 0.5 }

@derive(sack.World)
pub struct Market { pub ids: sack.Entities = sack.Entities.new(), pub shop: Shop = Shop {}, pub ui: gui.Ui = gui.Ui.new() }

/// The screen. A dialog lies over everything else, and Escape closes it.
fn stall(s: Shop, mut v: gui.View<Ask>) {
    v.col { mut v =>
        v.text("Coins ${s.coins}   Apples ${s.apples}")
        v.button("Shop", .Open(true), weight: .Main)
        v.slider("Volume", s.volume, Ask.Volume)
    }
    if s.open {
        v.dialog("Apples for sale", .Open(false)) { mut v => v.button("An apple for 10", .Buy, off: s.coins < 10) }
    }
}

impl sack.Game for Market {
    fn start(mut cx: sack.Ctx) -> Market { Market {} }
    fn update(mut w: Market, mut cx: sack.Ctx) {
        let s: view Shop = w.shop
        let asked = w.ui.show(mut cx) { mut v => stall(s, mut v) }
        for a in asked {
            match a {
                .Open(yes) => w.shop.open = yes
                .Buy => { w.shop.coins -= 10; w.shop.apples += 1 }
                .Volume(x) => w.shop.volume = x
            }
        }
    }
}

test "a player opens the shop, buys an apple and closes it" {
    let t = sack.headless<Market>()
    t.step(1)
    // The main button has the focus, so Enter presses it. Then the dialog has it.
    for _ in 0..2 { t.tap(.Enter); t.step(2) }
    assert t.world.ui.outline() == "Dialog \"Apples for sale\"\nText \"Apples for sale\"\nButton \"An apple for 10\" (focus)\n"
    t.tap(.Escape)
    t.step(2)
    assert t.world.shop.apples == 1 && t.world.ui.outline().contains("Coins 20   Apples 1")
    // With the mouse: point at a widget by its name.
    t.send(.Pointer(t.world.ui.place("Shop")))
    t.tap(.MouseLeft)
    t.step(2)
    assert t.world.shop.open && t.world.ui.problems().is_empty()
}

test "Market holds together" { assert sack.try_game<Market>() == "" }
```

To see it, `main` names the package that draws it, as `sack add gui` prints. The comment in [`engine/gui/package.blood`](../engine/gui/package.blood) lists every widget. `v.controls([JUMP, FIRE])` is a whole page on which players choose their own keys.

An explicit action binding claims that player's chosen movement buttons: bind Jump to W in settings, and W jumps without also moving through `move_dir` or `move_side`. Moving the binding elsewhere, clearing it or restoring its default gives the old buttons back. Each seat has its own choices; the analog stick, raw `held`/`pressed`/`released`, `axis` and `vector` keep their meaning. An action's declared defaults alone do not claim movement buttons.

New recordings include `movement 1`. An older recording still plays when no override claims a movement button; a saved choice or a rebind during that run is refused by name, before its first frame or at the frame of the rebind: "recorded before movement respected rebound keys; record it again". No movement policy is carried in input or snapshots.

### A test that presses Play

Wait for the title's state, press Enter, then wait for `playing()`. The limit below is a deadline for a broken or missing load, so a failed test ends; it does not prescribe how many frames loading takes. Use your own world in place of `Ready`. This complete example tries several loading delays, with loading work in `update` while gameplay stands still.

<!-- program: play -->
```blood
namespace guide.play

@derive(sack.World)
pub struct Ready {
    pub ids: sack.Entities = sack.Entities.new()
    pub front: pages.Front = pages.Front.new()
    pub updates: u64 = 0
    pub loading_for: u64 = 0
    pub ticks: u64 = 0
}

impl sack.Game for Ready {
    fn start(mut _cx: sack.Ctx) -> Ready { Ready {} }
    fn fixed_update(mut w: Ready, mut _cx: sack.Ctx) { w.ticks += 1 }
    fn update(mut w: Ready, mut cx: sack.Ctx) {
        w.updates += 1
        let progress = pages.Loading { part: if w.updates <= w.loading_for { 0.0 } else { 1.0 }, done: w.updates }
        let _ = w.front.show<()>(mut cx, pages.Look { title: "Ready", loading: progress }) { _ => {} }
        if w.front.begins() { w.ticks = 0 }
    }
}

/// Waits for the title and Play, returning false at either deadline.
fn press_play(mut t: sack.Sim<Ready>) -> bool {
    for _ in 0..600 {
        if t.world.front.page() == .Title { break }
        t.step(1)
    }
    if t.world.front.page() != .Title { return false }
    t.tap(.Enter)
    for _ in 0..600 {
        if t.world.front.playing() { return true }
        t.step(1)
    }
    t.world.front.playing()
}

test "Play follows the page state with short and long loading" {
    for delay in [0u64, 80, 200] {
        let t = sack.headless<Ready>(); t.world.loading_for = delay
        assert press_play(mut t)
        let before = t.world.ticks
        t.step(1)
        assert t.world.ticks == before + 1 && t.problem_text() == ""
    }
}

test "the Play recipe stops waiting when loading never finishes" {
    let t = sack.headless<Ready>(); t.world.loading_for = 10000
    assert !press_play(mut t) && t.cx.time.frame <= 600 && t.world.ticks == 0
}
```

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
takes `mut cx` first; its written signature is in [the API](api.md).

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

### Music, and sounds from files

A game needs `engine/sound` for more than a short sound now and then: for music, for a sound that repeats, and for one that comes from where something is. `sack add sound` brings it. `mixer.load` names a file, and the name is good at once:

<!-- program: tune -->
```blood
namespace guide.tune

const CALM: sack.Sound = sack.Sound { path: "calm.wav" }

@derive(sack.World)
pub struct Stage {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub sound: sound.Part = sound.Part {}
}

impl sack.Game for Stage {
    fn start(mut cx: sack.Ctx) -> Stage {
        let w = Stage {}
        // A song repeats until another one takes its place.
        let calm = w.sound.music.add(sound.Song { stems: [sound.Stem { clip: w.sound.mixer.load(mut cx, CALM) }] })
        w.sound.music.change(mut w.sound.mixer, calm)
        w
    }
    fn fixed_update(mut w: Stage, mut cx: sack.Ctx) { sound.step2(mut w.sound, w.transform, mut cx) }
}

test "the music begins when its file is there, and goes on" {
    let files: Map<str, Vec<u8>> = Map.new()
    files.insert("calm.wav", sound.encode_wav(48000, sound.sine(220.0, 0.3, 48000, 48000)))
    let t = sack.headless<Stage>(files: files)
    t.step(1)
    assert sound.peak(t.samples) == 0.0
    t.step(120)
    assert sound.peak(t.samples) > 0.2 && t.problem_text() == ""
}
```

Take WAV, FLAC or OGG, and a song as long as you like: one of more than ten seconds stays as its file and is decoded while it plays. A sound that somebody plays before its file has come waits for it. Only a shot or a step that would come too late is left out. The first page of `engine/sound/package.blood` says more, also about layers that come and go with the danger.

For walls, replace the sound step in a 3D game with `sound.step3_with_walls(mut w.sound, w.transform, mut cx, w.phys.space) { walls, path => walls.thickness(path.from, path.to) }`. `Space.thickness` in both physics packages measures metres of solid matter, including endpoints inside a solid, with overlapping colliders counted once and air gaps excluded. Its optional filter can select a sound-wall layer so the emitter and listener bodies do not block themselves. In 2D use `step2_with_walls` and `walls.thickness(path.from.truncate(), path.to.truncate())`. A new sound is answered before its first sample; at most sixteen new paths are asked per frame, and excess new voices wait silently. Older paths share four refresh calls per frame and slide to their new sound. The mixer keeps no callback or physics dependency. [Limits, known answers and measured cost](../engine/sound/WALLS.md).

Give a sound a short description beside its file: `const DOOR: sack.Sound = sack.Sound { path: "door.wav", caption: "sounds.door" }`. Add `sounds.door = a door creaks` to the menus' usual text table in each language. Playing it needs the same line as before: `cx.audio.play(DOOR, pan: -0.5)`. The mixer keeps the description too, including a sound in 3D and its direction from the listener who hears it best.

`pages.languages()` lists the built-in menu language codes, including regional versions such as `pt-PT`. Use it to check that each has your sound descriptions. `front.ui.texts.languages()` instead lists the languages your game has already added.

Whoever chooses **Sound captions** in settings sees `[a door creaks, left]` on a dark plate over the lower edge of the full-sized picture. One centred plate follows the longest visible line plus its padding, also for several descriptions. The plate appears only while there are words, stays in the safe area and above visible phone controls, and the pages keep their buttons clear of it. Letters follow the player's size up to twice the least; a small display shows fewer recent descriptions and wraps their words. **Reserve a caption band** keeps the optional permanent band below a fitted complete picture. Games without pages choose that with `sack.Wishes { captions: true, caption_band: true }`. `assert t.captions() == ["[a door creaks, left]"]` reads them in a silent test. Call `DOOR.problems()` or `mixer.problems(captions: true)` to find sounds that have no description. An older game with none keeps working.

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

## 9. Save the whole run and go on later

`sack.snapshot` turns the world and the context into bytes. `sack.restore` reads them back, and the run goes on as if it had never stopped. A snapshot from another build of the game is refused, and the message names the field that changed.

<!-- program: saving -->
```blood
namespace guide.saving

@derive(Copy, sack.Component)
pub struct Dice { pub shows: u64 = 1, pub again: sack.Timer = sack.Timer.new() }

@derive(sack.World)
pub struct Table { pub ids: sack.Entities = sack.Entities.new(), pub dice: sack.Store<Dice> = sack.Store.new(), pub sum: u64 = 0 }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Table, mut cx: sack.Ctx) }

/// Rolls every dice four times a second.
@derive(System)
fn roll(mut dice: sack.Store<Dice>, mut sum: u64, mut rng: sack.Rng, time: sack.Time) {
    sack.each(mut dice) { _, mut d => if d.again.every(time, 0.25) {
        d.shows = 1 + rng.below(6)
        sum += d.shows
    } }
}

impl sack.Game for Table {
    fn start(mut cx: sack.Ctx) -> Table {
        let w = Table {}
        for _ in 0..3 {
            let e = w.ids.spawn()
            w.dice.add(e, Dice {})
        }
        w
    }
    fn fixed_update(mut w: Table, mut cx: sack.Ctx) { System_for_roll(mut w, mut cx) }
}

test "a run that is read back rolls the same numbers" {
    let t = sack.headless<Table>(seed: 5)
    t.step(100)
    let saved = sack.snapshot(t.world, t.cx)?
    t.step(200)

    let later = sack.headless<Table>()
    sack.restore(mut later.world, mut later.cx, saved)?
    later.step(200)
    assert later.world.sum == t.world.sum && later.dump() == t.dump()

    // Bytes that are not a snapshot change nothing, and the error says why.
    let went = try sack.restore(mut later.world, mut later.cx, [1, 2, 3])
    assert went is .Err(e) && e.text().contains("not a snapshot") && later.dump() == t.dump()
}

test "Table holds together" { assert sack.try_game<Table>() == "" }
```

A game rarely calls the two itself. A system with `mut save: sack.Save` does it with one line each:

| Line | What it does |
|---|---|
| `save.keep_run("slot 1")` | Saves the run after this frame, with the other save data |
| `save.resume_run("slot 1")` | Goes on with that run after this frame. `start` may call it too |
| `save.has_run("slot 1")` | Says whether there is a run to go on with, for a menu or in `start` |
| `save.has_old_run("slot 1")` | Says whether there is a run from an older version, which cannot go on |
| `save.run_trouble()` | Says why the last of these did not work, or nothing |
| `save.write("farm", farm)` | Keeps progress, and outlives a version. A farm or an idle game uses this one, and reads it in `start` |

A saved run is for going on where the player stopped. It is lost when a new version of the game changes a component. A menu says so in its own words when a run is lost. Ask before you build it, because it cannot borrow `cx` while `show` has it:

```
let (go_on, old) = (cx.save.has_run("slot 1"), cx.save.has_old_run("slot 1"))
let sent = w.ui.show(mut cx) { mut v =>
    if go_on { v.button("Go on", .GoOn) } else if old { v.text("Your last run is from an older version. Begin a new one.") }
}
```

What outlives a run, such as a record, belongs in the save data and not in the world. The world goes back to what it was. Read a record where you show it, with `save.read<Profile>("profile") ?? Profile {}`. A copy in the world would go back with the run, and the title would forget a win. `draw_title` in [`examples/saltglass/shell.blood`](https://github.com/Stephanvs/Bloodsack/tree/main/examples/saltglass/shell.blood) reads it that way. So do the files that `cx.files.read` brought, and one that was still on its way is asked for again. What the player chose for this computer stays as it is now: the keys in `input.bindings`, `cx.wish(..)`, `window.fullscreen`, the options and the language of a `gui.Ui`, and the output and the bus volumes of a `sound.Mixer`.

For a record, `cx.save.keep_min("best-seconds", seconds)` and `cx.save.keep_max("best-points", points)` keep the first typed value or a strict improvement, returning whether it is a new record. Equal or worse values write nothing; there is no invented high or low sentinel. They use the same old-save handling as `read` and `write`. Call them from `fixed_update` or `update`, where saving is allowed.

The clips of a mixer, the assets of the package `assets`, and rigs are not in a snapshot. They stay as the running game loaded them, so load them before you go on with a run.

A button that was down at the save and is up when the run goes on gives `released` once, so nothing stays held. `input.interrupted()` says that the player did not let go of it.

A resource with `sack.Dump` written by hand needs `save`, `load` and `shape` too. `@derive(sack.Saved)` does the work of all three, also for private fields, and each is one line that calls it. The doc comment of `sack.Saved` shows them. `sack.try_game` names the field that lacks them.

### When the next version saves something else

A player who gets an update still has the save of the version before. `save.read` takes from it all that fits the type as it is now:

| The type has now | The player gets |
|---|---|
| a new field | its default, or `.None` for an `Option` |
| a field less | the rest |
| a larger kind of number, or a new variant of an enum | the old value |
| no room for the old value: a number that is too large, a variant that is gone | the default of that field. An entry of a list or a map is left out |
| another name for a field | the default, unless the field says its old name with `alias` |

So give every field a default. Leave the defaults out only where parts must fit together: a field without one is needed whole, and when a single value in it does not fit, the struct around it is not read at all. A list or a map without a default is needed whole in the same way.

A save that does not fit takes a few times as long to read as one that does, until the game writes it anew. For a profile nobody notices: 6 KB take a quarter of a millisecond. A large land of some megabytes takes 0.1 to 0.2 s, so read it once in `start` and not in every picture.

<!-- program: updates -->
```blood
namespace guide.updates

/// What outlives a run. In version 1.0 `victories` was `wins`, and the two names were one field `name`.
@derive(Eq, Show, std.Json)
pub struct Profile {
    @std.Json(alias: "wins") pub victories: u32 = 0
    pub first: str = ""
    pub last: str = ""
    /// The old field stays as an `Option` until its value has moved.
    @std.Json(omit_empty) pub name: Option<str> = .None
    pub garden: Garden = Garden { width: 1, plants: [0] }
}

/// These two belong together, so neither has a default.
@derive(Eq, Show, std.Json)
pub struct Garden { pub width: u32, pub plants: Vec<u8> }

/// Reads the profile, and moves what an older version kept elsewhere.
fn profile_of(save: sack.Save) -> Profile {
    let p = save.read<Profile>("profile") ?? Profile {}
    if p.name is .Some(whole) {
        let parts: Vec<str> = whole.split(" ")
        p.first = parts[0].clone()
        if parts.len() > 1 { p.last = parts[1].clone() }
        p.name = .None
    }
    p
}

/// The file with the saves, as version 1.0 left it on a disk. Never change it, and add the next one below it.
const V1_0: str = r#"[{"key":"profile","text":"{\"wins\":41,\"name\":\"Ada Lovelace\",\"garden\":{\"width\":2,\"plants\":[3,1]}}"}]"#

test "a player of 1.0 keeps all of their progress" {
    assert sack.old_save<Profile>(V1_0, "profile") == ""
}

@derive(sack.World)
pub struct Title { pub ids: sack.Entities = sack.Entities.new() }
impl sack.Game for Title { fn start(mut cx: sack.Ctx) -> Title { Title {} } }

test "the old name moves into the two new fields" {
    let t = sack.headless<Title>(saves: sack.salvage(V1_0).entries)
    let p = profile_of(t.cx.save)
    assert p.victories == 41 && p.first == "Ada" && p.last == "Lovelace" && p.garden.plants == [3, 1]
    t.cx.save.write("profile", p)
    t.step(1)
    assert t.cx.save.file().contains("victories") && !t.cx.save.file().contains("name") && t.problem_text() == ""
}
```

`old_save` answers with a line for each value that is not read, so a field that was renamed without `alias` shows up in the test and not at a player's. When a field is gone on purpose, say so: `gone: ["combo", "bag[].weight"]`, where `[]` stands for every entry of a list or a map.

For the constant, copy the `saves.json` of a game that you have played. It is in the folder with the name that you gave `platform.play`: in `%APPDATA%` on Windows, in `~/.local/share` on Linux, and in `~/Library/Application Support` on macOS. Or print `t.cx.save.file()` in a test.

Nothing is lost for good. Before a game writes over a save that its type does not read whole, a copy of it goes to `profile/old`, in the same file and at the same moment, and the next one to `profile/old2`. When the game first writes that key, `sack run` prints a line for each value that did not fit, and `t.problem_text()` has them in a test. A field that the type does not know shows in `old_save` alone. A later version can still fetch a copy with `save.read<Profile>("profile/old")`. There are at most five. The first one stays for ever, because it is from before the first change, and of the others the newest four. So leave the names from `profile/old` to `profile/old5` to the engine.

A damaged file is another matter, and rare, because the engine writes a second file and renames it when the disk has it. Then all entries that are whole are read, and the file as it was stays beside the new one as `saves.damaged.json`. Your player does not see what `sack run` prints, so tell them on the title page: `let damage = cx.save.damage()` before `show`, and `if damage != "" { v.text(damage) }` in it.

## 10. A small game in 3D

A yard with a floor, a wall with a door in it, a crate to push, and somebody who walks and jumps. The camera follows, and a lamp hangs over the door. Lengths are metres and `+Y` is up. The camera looks along `-Z`, so W walks that way. A model faces along `+Z`, towards the camera, until something turns it: `t.look_at(goal)`.

`sack.BOX` is one metre large. A `stretch` makes a door or a wall of it, and is then its sides in metres. The same numbers make the body, so what the player sees is what they run into.

<!-- program: yard -->
```blood
namespace guide.yard

const FLOOR: math.Vec3 = math.Vec3 { x: 40.0, y: 1.0, z: 40.0 }
const WALL: math.Vec3 = math.Vec3 { x: 4.0, y: 3.0, z: 0.3 }
const DOOR: math.Vec3 = math.Vec3 { x: 1.2, y: 2.2, z: 0.1 }
const CRATE: math.Vec3 = math.Vec3 { x: 0.8, y: 0.8, z: 0.8 }
const PAINT: sack.Color = sack.Color { r: 0.7, g: 0.3, b: 0.2, a: 1.0 }

/// A `phys3.Mover` is a character. It walks on the ground, climbs steps and pushes what is in its way.
@derive(sack.Entity)
pub struct HeroKind { pub transform: sack.Transform3, pub mover: phys3.Mover = phys3.Mover {} }

/// Everything else is a box. `Body.fixed()` stands still, and `Body {}` falls and can be pushed.
@derive(sack.Entity)
pub struct BoxKind { pub transform: sack.Transform3, pub mesh: sack.Mesh, pub body: phys3.Body = phys3.Body.fixed(), pub collider: phys3.Collider }

@derive(sack.World)
pub struct Yard {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub mesh: sack.Store<sack.Mesh> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
    pub heroes: sack.Spawns<HeroKind> = sack.Spawns.new()
    pub boxes: sack.Spawns<BoxKind> = sack.Spawns.new()
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Yard, mut cx: sack.Ctx) }

fn box_at(x: f32, y: f32, z: f32, sides: math.Vec3, color: sack.Color) -> BoxKind {
    BoxKind {
        transform: sack.Transform3.at(math.Vec3.new(x, y, z))
        mesh: sack.Mesh { model: sack.BOX, stretch: sides, color }
        // A crate of this density weighs 50 kg. Water has 1000.
        collider: phys3.Collider { shape: phys3.Shape.box(sides), density: 100.0 }
    }
}

/// The game says how fast. The mover says whether it stands on something, and the game adds the fall.
@derive(System)
fn steer(mut mover: sack.Store<phys3.Mover>, input: sack.Input, time: sack.Time) {
    let way = input.move_dir()
    sack.each(mut mover) { _, mut m =>
        m.velocity.x = way.x * 3.0
        m.velocity.z = 0.0 - way.y * 3.0
        if !m.grounded { m.velocity.y -= 9.81 * time.dt } else if input.pressed(.Space) { m.velocity.y = 4.5 }
    }
}

@derive(System)
fn show(mover: sack.Store<phys3.Mover>, transform: sack.Store<sack.Transform3>, mut scene: sack.Scene) {
    let .Some(e) = mover.first() else { return }
    let .Some(t) = transform.get(e) else { return }
    scene.model(sack.BALL, t.to_owned(), stretch: math.Vec3.new(0.6, 1.8, 0.6))
    scene.look(t.pos.add(math.Vec3.new(0.0, 2.5, 6.0)), t.pos)
    scene.sun(math.Vec3.new(-0.5, -1.0, -0.3))
    scene.light(sack.Light.lamp(1500.0), sack.Transform3.at(math.Vec3.new(0.0, 2.8, -5.0)))
}

impl sack.Game for Yard {
    fn start(mut cx: sack.Ctx) -> Yard {
        let w = Yard {}
        w.heroes.add(HeroKind { transform: sack.Transform3.at(math.Vec3.new(0.0, 1.0, 4.0)) })
        w.boxes.add(box_at(0.0, -0.5, 0.0, FLOOR, sack.Color.WHITE))
        w.boxes.add(box_at(-2.6, 1.5, -6.0, WALL, sack.Color.WHITE))
        w.boxes.add(box_at(2.6, 1.5, -6.0, WALL, sack.Color.WHITE))
        w.boxes.add(box_at(0.0, 1.1, -6.0, DOOR, PAINT))
        w.boxes.add(BoxKind { body: phys3.Body {}, ..box_at(0.0, 0.4, 1.0, CRATE, PAINT) })
        w
    }
    fn fixed_update(mut w: Yard, mut cx: sack.Ctx) {
        System_for_steer(mut w, mut cx)
        phys3.step(mut w.phys, mut w.transform, mut cx)
    }
    fn draw(w: Yard, mut cx: sack.Ctx) {
        sack.draw_meshes(mut cx, w.transform, w.mesh)
        System_for_show(w, mut cx)
    }
}

test "the hero pushes the crate against the door, and the door holds" {
    let t = sack.headless<Yard>()
    t.step(60)
    let hero = t.world.phys.mover.entities()[0]
    let crate = t.world.phys.body.entities()[4]
    t.hold(.W)
    t.step(360)
    let .Some(me) = t.world.transform.get(hero) else { return assert false }
    let .Some(it) = t.world.transform.get(crate) else { return assert false }
    // The middle of the crate lies half a crate before the door.
    assert (it.pos.z + 5.55).abs() < 0.1
    assert me.pos.z > it.pos.z
    assert t.scene.eye.pos.distance(me.pos) < 7.0
    assert t.scene.lights.len() == 2
}

test "the hero jumps and lands" {
    let t = sack.headless<Yard>()
    t.step(60)
    t.tap(.Space)
    t.step(20)
    assert t.world.phys.mover.one() is .Some(a) && !a.grounded
    t.step(60)
    assert t.world.phys.mover.one() is .Some(b) && b.grounded
}

test "Yard holds together" { assert sack.try_game<Yard>() == "" }
```

To see it in a window, put the program in a file without `_tests` in its name, such as `yard.blood`. Blood builds no test files, so a `main` in one cannot be started. The tests of this program may stay in the same file. Then add a `main`:

<!-- window: yard -->
```blood
pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native } { platform.play<Yard>("yard") }
}
```

The package `platform` opens the window. What `main` may use stands in `package.blood`: take the lines `entry`, `caps` and `Dep { name: "platform", .. }` from a game that `sack new` wrote, and add `Dep { name: "phys3" }`. `blood run guide.yard.main` starts it. What `caps` allows is for `main` alone. The hooks of the game still cannot read a file or start a thread. In a project from `sack new`, `sack add phys3` brings the package.

A camera that glides, stays out of walls and rides on rails is in `engine/cine`: `cine.Cam3.follow()`. A model from a glTF file takes the place of the ball when you name it: `sack.Model { path: "models/hero.glb" }`. The host loads it when the game first draws it. To stand on it, load it with `assets` too: `let (points, corners) = model.triangles()` has the parts where the file puts them, and `space.add_triangles(points, corners)` answers the shape for a `phys3.Collider`. Ground from your own triangles takes the same call, and `platform.play_with` draws it with `models: [platform.NamedModel { path: "hill", model }]`. `sack.Light` has torches, street lamps and a noon by name.

A point lamp inside a rigid opaque model with at most 4096 triangles and no more than half a metre across on any world axis treats a closed shell as its body and shines through it, while the sun and other lamps still see its shadow. The closure test uses 26 fixed directions and is cached per mesh and source position; open lanterns, bending models and larger enclosures keep their shadows, while larger closed shells and models above the triangle limit get a named problem when they contain a lamp.

Offer `lens.Camera.set_player(lens.Player { reflections: .ScreenAndRays })` from the game's settings callback; `platform.Native` supplies the adapter and the default stays `.Screen`. The browser builder carries the adapter only when game source names this choice or explicitly provides `rays.Tracing`. Devices with four storage textures keep Screen. Live desktop and browser hosts draw Screen while both scene programs prepare, then change over with fresh reflection history. The unseen things can take tens of seconds to appear on a cold browser visit. Exact runs and screenshots wait for the programs, keeping their pictures repeatable. [Browser measurements and limits](design/research/mirrors-rays-web.md) separate startup cost from desktop frame time.
It adds roughly 0.15 ms at 720p or 0.30 to 0.44 ms at 1440p in two small desktop scenes, plus the shared ray scene's memory; Low quality and small devices use the screen alone.
It pays on smooth floors, metal and water that should reflect something behind the camera. [Pictures, measurements and limits](design/research/mirrors-rays.md).

<!-- car recipe -->
### Driving a car

Add a `phys3.Car` to `w.phys.car` on the same entity as a dynamic body, collider and transform. Set its controls in `fixed_update`, then call `phys3.step` once. The step finds the entity's body, drives the car and retains its changing wheel data from its very first step. No separate initialization step or body ID is needed.

Use `car.edit(entity) { mut car => ... }` for one car, or `sack.each` for several. Read its wheels with `car.get(entity)`; `wheel.pose(transform)` gives each wheel's complete drawing transform. Its optional second transform places a rim, tyre or another model part relative to the wheel. The chassis's scale, suspension, steering and rolling are included. A program that uses a bare `phys3.Space` instead of a Part can still pass `body: id` to `Car.four` and call `space.drive` itself.

This complete game uses only built-in models. It accelerates with W or the right trigger, reverses with S or the left trigger, steers with A/D or the left stick, and brakes with Space or the bottom gamepad button. Its actions can use the same rebinding UI as other games. The three tests check the first step, retained wheels, pushing a crate and continuing from a snapshot. In this repository `blood run guide.car.main` opens it. In a project from `sack new --3d`, add `phys3` and use this world in the project's `main`.

<!-- file: examples/phys3_check/guide_car.blood -->
```blood
/// A complete car game: W/S drive, A/D or the left stick steer, and Space brakes.
namespace guide.car

const FORWARD: sack.Action = sack.Action { name: "Accelerate", buttons: [.W, .PadR2] }
const REVERSE: sack.Action = sack.Action { name: "Reverse", buttons: [.S, .PadL2] }
const LEFT: sack.Action = sack.Action { name: "Steer left", buttons: [.A] }
const RIGHT: sack.Action = sack.Action { name: "Steer right", buttons: [.D] }
const BRAKE: sack.Action = sack.Action { name: "Brake", buttons: [.Space, .PadSouth] }

/// Physics keeps the bodies, car controls and changing wheel state together.
@derive(sack.World)
pub struct Driving {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub mesh: sack.Store<sack.Mesh> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
}

fn box(mut w: Driving, pos: math.Vec3, sides: math.Vec3, body: phys3.Body, density: f32, colour: sack.Color) -> sack.Id {
    let e = w.ids.spawn()
    w.transform.add(e, sack.Transform3.at(pos))
    w.mesh.add(e, sack.Mesh { model: sack.BOX, stretch: sides, color: colour })
    w.phys.body.add(e, body)
    w.phys.collider.add(e, phys3.Collider { shape: phys3.Shape.box(sides), density })
    e
}

impl sack.Game for Driving {
    fn start(mut cx: sack.Ctx) -> Driving {
        let w = Driving {}
        let _ = box(mut w, math.Vec3.new(0.0, -0.5, 0.0), math.Vec3.new(200.0, 1.0, 200.0), phys3.Body.fixed(), 100.0, sack.Color.GRAY)
        let chassis = box(mut w, math.Vec3.new(0.0, 1.0, -8.0), math.Vec3.new(1.8, 0.6, 4.0), phys3.Body {}, 280.0, sack.Color.ORANGE)
        w.phys.car.add(chassis, phys3.Car.four(half: math.Vec3.new(0.8, 0.1, 1.3)))
        let _ = box(mut w, math.Vec3.new(0.0, 0.4, 8.0), math.Vec3.splat(0.8), phys3.Body {}, 100.0, sack.Color.GREEN)
        w
    }
    fn fixed_update(mut w: Driving, mut cx: sack.Ctx) {
        sack.each(mut w.phys.car) { _e, mut car =>
            car.throttle = (if FORWARD.held(cx.input) { 1.0 } else { 0.0 }) - (if REVERSE.held(cx.input) { 1.0 } else { 0.0 })
            car.steer = std.num.clamp((if RIGHT.held(cx.input) { 1.0 } else { 0.0 }) - (if LEFT.held(cx.input) { 1.0 } else { 0.0 }) + cx.input.stick(.Left).x, -1.0, 1.0)
            car.brake = if BRAKE.held(cx.input) { 1.0 } else { 0.0 }
        }
        phys3.step(mut w.phys, mut w.transform, mut cx)
    }
    fn draw(w: Driving, mut cx: sack.Ctx) {
        sack.draw_meshes(mut cx, w.transform, w.mesh)
        sack.read2(w.phys.car, w.transform) { _e, car, t =>
            for wheel in car.wheels {
                cx.scene.model(sack.BALL, wheel.pose(t), stretch: math.Vec3.new(0.28, wheel.radius * 2.0, wheel.radius * 2.0), color: sack.Color.BLACK)
            }
            cx.scene.look(t.pos.add(math.Vec3.new(0.0, 4.0, -9.0)), t.pos.add(math.Vec3.new(0.0, 0.5, 3.0)))
        }
        cx.scene.sun(math.Vec3.new(-0.5, -1.0, -0.3))
    }
}

/// Opens the car game with the ordinary native host.
pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native } { platform.play<Driving>("A car") }
}

test "guide car components are ready at start and acquire their body on the first positive tick" {
    let t = sack.headless<Driving>()
    let .Some(e) = t.world.phys.car.first() else { assert false; return }
    assert t.world.phys.body_of(e).is_none() && t.cx.time.tick == 0
    assert t.world.transform.get(e) is .Some(at) && at.pos == math.Vec3.new(0.0, 1.0, -8.0)
    t.step(1)
    let .Some(car) = t.world.phys.car.get(e) else { assert false; return }
    assert t.world.phys.body_of(e) == .Some(car.body) && t.world.phys.space.has(car.body)
    assert t.problem_text() == ""
}

test "the guide car keeps its wheel state while accelerating and pushing a crate" {
    let t = sack.headless<Driving>(); t.step(120)
    t.hold(.W); t.step(120)
    let .Some(before) = t.world.phys.car.one() else { assert false; return }
    let turned = before.wheels[0].turned
    assert before.speed > 5.0 && before.wheels.all { wheel => wheel.ground.is_some() }
    t.step(120)
    let .Some(after) = t.world.phys.car.one() else { assert false; return }
    assert after.wheels[0].turned > turned + 10.0
    sack.read2(t.world.phys.body, t.world.transform) { e, body, at =>
        if body.kind == .Dynamic && !t.world.phys.car.has(e) { assert at.pos.z > 8.5 }
    }
    assert t.problem_text() == ""
}

test "the complete guide car continues from a snapshot with the same retained wheels" {
    let t = sack.headless<Driving>(); t.step(120); t.hold(.W); t.step(90)
    let back = sack.headless<Driving>()
    sack.restore(mut back.world, mut back.cx, sack.snapshot(t.world, t.cx)?)?
    // A resumed live run releases held inputs. Supply the same controls to both continuations.
    back.hold(.W)
    for _ in 0..60 { t.step(1); back.step(1); assert t.dump() == back.dump() }
    assert t.problem_text() == "" && back.problem_text() == ""
}
```
<!-- end car recipe -->

### Picking up a crate

Keep a `phys3.Hold` in the world and call `hand.update(mut w.phys, target, cx.time)` before `phys3.step`. `target` is a world point for the hand. `pick_nearest` searches the bodies already seen by physics; hand it the game's component store and a test for which things may be carried. `drop` leaves the body's gravity and momentum intact; `throw` adds an impulse. A blocked hand lets go after half a second, and `released()` returns its reason once. Reach, force, allowed gap and wait are settings on the hand. `phys2.Hold` has the same calls with `Vec2`.

<!-- program: carry_body -->
```blood
namespace guide.carry_body

@derive(sack.Component)
pub struct Supply { pub loose: bool = true }

@derive(sack.World)
pub struct Yard {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub supplies: sack.Store<Supply> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
    pub hand: phys3.Hold = phys3.Hold.new()
}

test "the hand carries an eligible body and throws it with momentum" {
    let w = Yard {}
    let e = w.ids.spawn()
    w.transform.add(e, sack.Transform3 {})
    w.supplies.add(e, Supply {})
    w.phys.body.add(e, phys3.Body { mass: .Some(10.0) })
    w.phys.collider.add(e, phys3.Collider.of(phys3.Shape.box(math.Vec3.ONE)))
    let cx = sack.Ctx {}
    cx.time.dt = sack.TICK
    phys3.step_for(mut w.phys, mut w.transform, mut cx, 0.0)
    let target = math.Vec3.new(0.0, 1.5, 0.0)
    assert w.hand.pick_nearest(mut w.phys, math.Vec3.ZERO, target, w.supplies) { item => item.loose } == .Some(e)
    for _ in 0..60 {
        w.hand.update(mut w.phys, target, cx.time)
        phys3.step(mut w.phys, mut w.transform, mut cx)
    }
    assert w.transform.get(e) is .Some(t) && t.pos.y > 1.4
    w.hand.throw(mut w.phys, math.Vec3.new(100.0, 0.0, 0.0))
    assert w.hand.held() is .None && w.hand.released() == .Some(.Thrown)
}
```

### Ground from heights

`worlds.Terrain.new(32, 2.0)` asks for 32 **cells** on each side, spaced two metres apart, with 33 heights along an edge. The cell count rounds up to a power of two: asking for 33 cells gives 64 cells, not 32 cells with 33 vertices.

`sack add ground` brings the terrain renderer; `sack add phys3` brings collision. Keep `worlds.Terrain` in a component store and place each terrain with its `Transform3`. In `fixed_update`, call `w.phys.stand_on(w.terrain, w.transform)` before physics. In `main`, provide `ground.Show` after `platform.Native` and lend `ground.show(w.terrain, w.transform)` through `platform.play_with`. Those two calls use the same triangles and the same origin: the first height is at local X=0,Z=0. Put the terrain where you want it once; no separate drawing offset or `NamedModel` is needed.

If your world also contains `worlds.Part` for levels, use its `worlds.ground` store instead of adding another `Store<worlds.Terrain>`.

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

A centred model can still belong to a rooted entity: a four-metre crown uses `sack.Mesh { model: sack.BALL, stretch: math.Vec3.splat(4.0), offset: math.Vec3.new(0.0, 2.0, 0.0) }`. Its level position stays at the roots; the entity transform turns and scales the visual offset. `Mesh.stretch` does not scale that offset, and colliders keep their own origin. Drawing, bounds, picking and level-builder surface hits agree. [A complete rooted-tree test](../examples/worlds_check/mesh_origin_tests.blood) shows the default without a per-tree height correction.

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

`t.paint_weights(x, z, radius, math.Vec4.new(0.25, 0.75, 0.0, 0.0))` paints a mix with a soft rim. Its optional last argument is strength, from zero to one; repeated strokes build up coverage. `t.paint(x, z, radius, .Some(index), 0.2)` softly paints one material. All-zero weights or `.None` softly erase it. Coverage is saved to eight-bit precision; the uncovered share keeps automatic placement. `ground.weights(t, x, z, style)` reads the blended weights before picture-height blending.

Picture height, or brightness without a height map, keeps detail along material seams. Small, slow variation breaks straight height and slope boundaries. Offset samples turn too. Two scales eightfold apart blend by the pixel footprint and the image's actual dimensions. Fine grain remains while the 16x anisotropic sampler can resolve it; farther away, the repeat grows rather than shrinking into rows. Colour always samples the picture. Normal and height relief weaken in proportion to the growing sample size. Material images use mip chains; normal and height mips filter numeric data. Empty `layers` keeps the plain shader and does not allocate a paint buffer. The browser build carries the same `ground.Show` and the original `platform.play_with` loan. Hosts with separate frame calls use `ground.keep_ground()` and `ground.drop_ground(handle)` through `render.Retained`; ordinary desktop scopes need no handle. [The browser example](../examples/web_ground_check/README.md) includes dig, paint and graphics-device recovery.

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
[the small example](../examples/ground_source_check/) supplies heights, holes and materials.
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
[The paging record](design/world-pages.md) has the pictures and measured limits.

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
replay. Ordinary `open` retains edited pages in this run. [Proof and measured costs](design/research/ground-edits.md).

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
[Storage proof and limits](design/research/ground-saving.md).

### A body that floats

`sack add liquid` brings the water. A `Pool` transform is the middle of its floor; its calm surface is `depth` above that. Give a body `liquid.Float` too. Call `liquid.step_with` before `phys3.step`: it reads each body's actual mass and motion and applies buoyancy. `Float` holds only size and drag. Own physics implements the small `sack.Bodies` contract; the liquid never depends on `phys3`. For pools and pours without floating bodies, use `liquid.step`.

<!-- program: floating_body -->
```blood
namespace guide.floating_body

const SIZE: math.Vec3 = math.Vec3 { x: 0.8, y: 0.8, z: 0.8 }

@derive(sack.Entity)
pub struct Wood {
    pub transform: sack.Transform3 = sack.Transform3.at(math.Vec3.new(0.0, 1.0, 0.0))
    pub body: phys3.Body = phys3.Body { mass: .Some(100.0) }
    pub collider: phys3.Collider = phys3.Collider.of(phys3.Shape.box(SIZE))
    pub floating: liquid.Float = liquid.Float { size: SIZE }
}

@derive(sack.Entity)
pub struct Bowl {
    pub transform: sack.Transform3 = sack.Transform3.at(math.Vec3.new(0.0, -2.0, 0.0))
    pub pool: liquid.Pool = liquid.Pool { size: math.Vec3.new(4.0, 3.0, 4.0), depth: 2.0, cell: 0.5 }
}

@derive(sack.World)
pub struct Water {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
    pub liquid: liquid.Part = liquid.Part {}
    pub woods: sack.Spawns<Wood> = sack.Spawns.new()
    pub bowls: sack.Spawns<Bowl> = sack.Spawns.new()
}

impl sack.Game for Water {
    fn start(mut cx: sack.Ctx) -> Water {
        let w = Water {}
        w.woods.add(Wood {})
        w.bowls.add(Bowl {})
        w
    }
    fn fixed_update(mut w: Water, mut cx: sack.Ctx) {
        liquid.step_with(mut w.liquid, w.transform, mut w.phys, mut cx)
        phys3.step(mut w.phys, mut w.transform, mut cx)
    }
}

test "wood settles across the waterline without a window or a graphics card" {
    let t = sack.headless<Water>()
    t.step(360)
    let .Some(e) = t.world.phys.body.first() else { return assert false }
    let .Some(at) = t.world.transform.get(e) else { return assert false }
    assert at.pos.y > 0.05 && at.pos.y < 0.4
    assert t.problem_text() == ""
}
```

For pictures, provide `liquid.Show` after `platform.Native` and call `liquid.show(w.liquid, w.transform)` in the closure of `platform.play_with`, beside `screen.show`. A newly created pool appears at its calm level on the first picture, also behind a paused title or loading page; no bootstrap simulation is needed. The fixed step never reads waves from the graphics card.

Open water is a saved `liquid.Sea { level: 0.0, wind: 6.0 }`, lent with `liquid.show_sea(w.sea)` under the same `liquid.Show`. There is no distant plate edge or pool solver. `w.sea.height(at, cx.time)` and `slope` use the same gravity waves as the picture, from 2.5 metres in wavelength up; smaller ripples only change the drawn normal. Drawing takes the scene's own picture time, so it interpolates with the game and stops while paused. With default coastal water, take the seabed about 8 metres below the mean surface before ending its mesh; `clearness: 4.0` makes tropical water and needs about 32 metres with the default matter. Pools and sea share sun, sky, absorption, scattering, refraction and air haze. Clear water reflects visible opaque things with a bounded screen search; a miss keeps the sky. The sea adds a narrow wave-driven foam line and wets visible ground and models near the waterline. Give a crate or closed box hull the same `liquid.Float` and pass `sea: .Some(w.sea)` to `liquid.step_with`, before the physics step. Its eight sample prisms use the saved sea at fixed-step `cx.time.now`, with no card feedback. A supported pool owns each sample within its XZ footprint, including an empty pool; the sea supplies the rest. [Details and the numerical probe](../engine/liquid/README.md).

A camera from `cine` needs a `cine.Subject` on the keeper and a `cine.Cam3` on another entity. Run `cine.step3` after physics, and `cine.show3` in `draw`. For walls use the two halves `cine.aim3` and `cine.System_for_settle3`, with the ray or ball answers between them as the public API shows. `Cam3.orbit()` turns only when the game calls `cam.turn`; `View3.ahead()` and `View3.right()` give movement relative to it.

`fx.library()` lists the built-in effects. `fx.smoke_column()` is rising volume smoke, and `fx.campfire()` includes flames, embers, smoke and light. Learn each description once with `stage.learn`. For something that moves, give its entity `fx.Playing { effect: smoke, offset: ... }` beside its `Transform3`; `fx.step3` follows that transform and keeps older smoke behind it.

For GPU smoke, declare `pub fx: fx.Part = fx.Part.for_picture()` in the world and call `fx.step3` in `fixed_update` after movement. The world prepares its orders after updates; no `move_to_card` or `hand_over` call is needed. Provide `scenery.Scenery` in `main` and lend `scenery.show(scenery.Shown { effects: .Some(w.fx.stage) })` in the same `platform.play_with` closure as the other drawing layers. `fx.Part {}` keeps particles on the processor for gameplay to read. The small test below prepares a loan by hand, as a derived world does automatically.

<!-- program: moving_smoke -->
```blood
namespace guide.moving_smoke

test "the smoke library attaches exhaust to a moving thing and hands its steps to drawing" {
    assert (fx.library().any { e => e.name == "smoke_column" })
    assert (fx.library().any { e => e.name == "campfire" })
    let effects = fx.Part.for_picture()
    let smoke = effects.stage.learn(fx.smoke_column())
    let _ = effects.stage.learn(fx.campfire())
    let ids = sack.Entities.new()
    let transforms: sack.Store<sack.Transform3> = sack.Store.new()
    let boat = ids.spawn()
    transforms.add(boat, sack.Transform3 {})
    effects.playing.add(boat, fx.Playing { effect: smoke, offset: math.Vec3.new(0.0, 1.5, -1.0) })
    let cx = sack.Ctx {}
    cx.time.dt = 1.0 / 60.0
    fx.step3(mut effects, transforms, mut cx)
    transforms.edit(boat) { mut at => at.pos.x = 2.0 }
    fx.step3(mut effects, transforms, mut cx)
    assert effects.stage.playing() == 1
    assert effects.stage.run(0).place.pos == math.Vec3.new(2.0, 1.5, -1.0)
    sack.prepare_picture(mut effects.stage, mut cx.scene)
    assert !effects.stage.handed_over().list.is_empty()
    assert effects.stage.is_on_card()
    assert effects.problems().is_empty()
}
```

Two texts at `.TopLeft` lie on top of each other: put them inside `v.col(at: .TopLeft) { ... }` to read them one below the other.

Flat `fx.rain()` already contains its cloud height. Its root can follow a player in X and Z; keep Y=0, no turn and scale 1. A wrong height, rotation or scale is refused by name in `fx.Stage.problems`, which `fx.step3` passes to `cx.problems`. For hills and water, use one line in place of `fx.rain()`: `fx.rain_on(fx.Ground.sampled(16.0, 65) { x, z => highest_surface(x, z) })`. Here `highest_surface` is the game's height function, returning the highest of terrain, pond and sea at world X,Z. For this sampled version keep the root at `sack.Transform3 {}`: moving it would carry the hills along too, so X/Z movement is refused. Its cloud covers the entire sampled square without following the player, and drops keep their splash and death behavior on its surface. There is no floor-replacement loop. Sampling happens once when the description is made; learn it anew after changing those surfaces.

Say the hour in the place of a sun, `scene.day(19.5)`, and the sun, its colour, the sky and all the light from it follow, from sunrise to a night with a moon. `sack add air` brings a real sky for it, with clouds, haze and fog. Its layer goes into `main`: see [`engine/air`](../engine/air/package.blood).

## 11. A character from a file

You have a model of a character from a shop or an artist: a `.glb` or `.gltf` file with pictures, a skeleton and clips. This game shows it, and it walks where the arrow keys point.

1. Put the file in the folder `assets` of your game. Its name there is what `sack.Model` names.
2. The package `figure` plays its clips. `sack add figure` brings it into a project of the tool, and `package.blood` lists it: `Dep { name: "figure" }`.

<!-- file: examples/stroll/stroll.blood -->
```blood
/// A character from a downloaded file walks where the arrow keys point, and strikes with the space bar.
namespace stroll

@derive(sack.World)
pub struct Stroll {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub mesh: sack.Store<sack.Mesh> = sack.Store.new()
    pub people: figure.Part = figure.Part {}
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Stroll, mut cx: sack.Ctx) }

/// Metres a second.
const SPEED: f32 = 1.0

/// Walks and turns with the arrow keys. The names of the clips are those in the file.
@derive(System)
fn walk(mut transform: sack.Store<sack.Transform3>, mut people: sack.Store<figure.Figure>, input: sack.Input, time: sack.Time) {
    let way = input.move_dir()
    let goes = way != math.Vec2.ZERO
    sack.both2(mut transform, mut people) { _, mut t, mut f =>
        if input.pressed(.Space) {
            f.clip = "1H_Melee_Attack_Chop"
            f.once = true
            // From its start, also when the last blow is not over.
            f.again()
        }
        // A blow goes on to its end, and then the character stands or walks again.
        if !f.once || f.ended() {
            f.once = false
            f.clip = if goes { "Walking_A" } else { "Idle" }
        }
        // The feet step as fast as the character moves.
        f.pace = if goes && !f.once { SPEED } else { 0.0 }
        if goes && !f.once {
            let to = math.Vec3.new(way.x, 0.0, -way.y)
            t.look_at(t.pos.add(to))
            t.pos = t.pos.add(to.scale(SPEED * time.dt))
        }
    }
}

@derive(System)
fn light_up(mut scene: sack.Scene) {
    scene.look(math.Vec3.new(0.0, 2.5, 5.0), math.Vec3.new(0.0, 1.0, 0.0))
    scene.sun(math.Vec3.new(-0.5, -1.0, -0.6))
    scene.model(sack.GROUND, sack.Transform3 {})
}

impl sack.Game for Stroll {
    fn start(mut cx: sack.Ctx) -> Stroll {
        let w = Stroll {}
        let hero = w.ids.spawn()
        w.transform.add(hero, sack.Transform3 {})
        w.mesh.add(hero, sack.Mesh { model: sack.Model { path: "rogue.glb" } })
        w.people.figure.add(hero, figure.Figure {})
        w
    }
    fn fixed_update(mut w: Stroll, mut cx: sack.Ctx) {
        System_for_walk(mut w, mut cx)
        // Plays the clip and bends the mesh.
        figure.step(mut w.people, w.transform, mut w.mesh, mut cx)
    }
    // Loads the file. This goes on while the game is paused, so whatever loads stands here.
    fn update(mut w: Stroll, mut cx: sack.Ctx) { w.people.exchange(w.mesh, mut cx) }
    fn draw(w: Stroll, mut cx: sack.Ctx) {
        System_for_light_up(w, mut cx)
        sack.draw_meshes(mut cx, w.transform, w.mesh)
        for line in w.people.problems() { cx.scene.ui.text(line) }
    }
}
```

| Line | What it does |
|---|---|
| `sack.Mesh { model: .. }` | Shows the model where the `Transform3` of the entity is. The pictures come along |
| `figure.Figure {}` | Lets it play clips. `clip` is a name from the file, and `w.people.clips("rogue.glb")` lists them |
| `f.once`, `f.again()`, `f.ended()` | A blow plays once. `again` starts it over, or the second blow would show nothing. `ended` says that it is over |
| `f.pace` | How fast the character moves, in metres a second. Then its feet do not slide. Below 0 it walks backwards |
| `f.feet` | How far the feet are below the place of the entity. A body of `phys3` has its place in the middle, so write `f.feet = m.feet()` for its `phys3.Mover`, or the character floats |
| `figure.step(..)` | Plays every character on by a step and bends its mesh. It stands in `fixed_update`, after your own systems |
| `w.people.exchange(..)` | Loads the files that the meshes name. It stands in `update`, which goes on while the game is paused |
| `scene.look`, `scene.sun` | The camera and the light. The game sets both again for every picture |
| `sack.draw_meshes(..)` | Draws every entity with a mesh. In 3D nothing draws itself |
| `w.people.problems()` | What is wrong: a file that is missing, a clip that is not in it |

A character in a file looks along `+Z`, and up is `+Y`. A unit is a metre.

**How detailed may a character be?** As detailed as you like, for a crowd that stands farther away. The engine makes simpler versions of every model by itself and shows them where nobody can tell the difference. `sack bake` and `sack pack` make them for good. While you work, a thread makes them after the game has started. Milliseconds of an RTX 3090 for the picture and the shadows of the sun, at 2560 by 1440:

| Crowd | Without them | With them |
|---|---|---|
| 200 characters of 4,000 triangles, 30 to 100 metres away | 0.4 | 0.4 |
| 200 characters of 70,000 triangles, 30 to 100 metres away | 3.0 | 0.6 |
| 1,000 characters of 70,000 triangles, up to 200 metres away | 12.8 | 1.4 |

A light character gains nothing and needs nothing. Close to the camera every one is drawn whole, so a crowd in front of it costs what its triangles cost.

Whatever loads stands in `update`. On a loading page `fixed_update` stands still, and a character that is loaded there would never come. With [`engine/pages`](../engine/pages/package.blood) the page waits for the characters when you write `loading: pages.progress(w.people.store)` in its `Look`.

The meshes and the pictures need no line of yours. `draw` goes on behind the page, and the page stays until every model and picture that you draw there is loaded. So draw your game also while a page is open: with `if !w.front.playing() { return }` at the top of `draw` the page has nothing to wait for. It does not know what no picture has named yet, such as an enemy that comes in after a minute.

On SDL, the host first shows a plain progress bar while it prepares the chosen drawing programs. As soon as the menu painter is ready, it shows the UI lent with `screen.show` over a plain colour, leaving the 3D scene out until its chosen programs are ready. The same letters, images and buffers continue into the complete game picture. A game without a lent UI keeps the host bar. The window continues taking events between portions. One driver call cannot be divided and can still make an update stutter. Other settings are made when requested, and a program missing from the inventory is made on demand and named once in `problems()`; the gap does not end the game.

Lend an empty GPU effects stage during loading too. When a bank is deliberately hidden until later, declare it with `scenery.Shown { known: .Some(w.fx.stage) }`. That prepares its learned programs and resources without playing its pending steps. A plain 2D game without a loading page keeps its on-demand opening path.

The same Scenery loan works in browser builds on core WebGPU limits, without optional features. [The browser effects example](../examples/web_scenery/README.md) and [its native comparisons](design/research/scenery-browser.md) cover fire, sparks, card smoke, volume smoke, integer particle budgets and device recovery. A recovered device discards flying GPU particles; continuing streams refill as the game takes new fixed steps. Browser GPU particles use a visual tolerance rather than native bit equality. Gameplay that needs particle facts uses a CPU stage.

When a game begins anew, give the new world the files of the old one. In the function that makes it, write `people: figure.Part { figure: sack.Store.new(), ..people }`, where `people` is `std.mem.replace(mut w.people, figure.Part {})`. Otherwise the clips load again, and the hero stands stiff for the first few pictures.

While you work on the file, start the game with `--watch`: `blood run stroll.cli.main -- --watch`. The mesh, the pictures and the clips are then new as soon as you save them. A run in which a file changed cannot be played back with `--replay`, because no folder holds both forms of the file.

The model here is `examples/walkers/assets/rogue.glb`, which is in the public domain. A test gives it to the game as bytes, because a test reads no asset folder by itself: `provide { std.sys.Host } { sack.headless<Stroll>(files: headless.files()?) }`. `headless.files()` reads the folder `assets`, and `headless.files("examples/walkers/assets")` another one. A game from `sack new` has it in its first test. `main` is the one of program 10, in a package of its own: [`examples/stroll_cli`](../examples/stroll_cli/).

### Choosing animation by where the character should go

`anim.Matcher` replaces the hand-written animation state machine. Bake a shared `anim.MotionSet`
after loading ordinary clips and registering the two feet. The one `m.follow` call below takes a
world-space stick velocity and the actual character transform. It predicts a curved path, chooses a
clip and second, and keeps the existing inertial transitions and foot locks. Pass the remaining
`nav.Route.points` to `anim.Trajectory.way` for a navigation path. The inspector shows the candidate,
pose and path errors, and whether it caused a transition.

This complete example draws the character's joints. `matching.collection()` supplies the disclosed
procedural stand-in clips in [examples/matching/clips.blood](../examples/matching/clips.blood); they
are not motion capture. For glTF, bake the same set from the rig and clip handles that the file loaded.
The [design and measurements](design/motion-matching.md) give the limits and the comparison.

<!-- motion-matching-program -->
<!-- file: examples/matching/matching.blood -->
```blood
/// A whole game with one new animation component and one selection call. See clips.blood for the
/// generated stand-in assets; a loaded glTF rig uses the same MotionSet.build call.
namespace matching

/// A character follows the world-space direction of the arrow keys, without an animation state machine.
@derive(sack.World)
pub struct Matching {
    pub ids: sack.Entities = sack.Entities.new()
    pub anim: anim.Part = anim.Part {}
    pub matcher: sack.Store<anim.Matcher> = sack.Store.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub set: anim.MotionSet
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Matching, mut cx: sack.Ctx) }

@derive(System)
fn follow(mut matcher: sack.Store<anim.Matcher>, mut animator: sack.Store<anim.Animator>, transform: sack.Store<sack.Transform3>, rigs: anim.Rigs, set: anim.MotionSet, input: sack.Input) {
    let stick = input.move_dir()
    let wanted = math.Vec3.new(stick.x, 0.0, -stick.y).scale(2.4)
    sack.both3(mut matcher, mut animator, transform) { _, mut m, mut a, t =>
        m.follow(set, rigs.get(a.rig), mut a, anim.Trajectory.velocity(wanted, t))
    }
}

@derive(System)
fn feet(mut animator: sack.Store<anim.Animator>, transform: sack.Store<sack.Transform3>, rigs: anim.Rigs, time: sack.Time) {
    sack.each2(mut animator, transform) { _, mut a, t =>
        a.stand(rigs.get(a.rig), anim.Transform { pos: t.pos, rotation: t.rotation }, time.dt) { _ => anim.Ground {} }
    }
}

@derive(System)
fn draw(animator: sack.Store<anim.Animator>, transform: sack.Store<sack.Transform3>, mut scene: sack.Scene) {
    scene.sun(math.Vec3.new(-0.5, -1.0, -0.5))
    scene.model(sack.GROUND, sack.Transform3 {})
    sack.read2(animator, transform) { _, a, t =>
        scene.look(t.pos.add(math.Vec3.new(2.5, 2.0, 4.0)), t.pos.add(math.Vec3.Y.scale(0.7)))
        for joint in a.model {
            scene.model(sack.BALL, sack.Transform3 { pos: t.pos.add(t.rotation.mul_vec3(joint.pos())), scale: 0.07 }, color: sack.Color.rgb(0.25, 0.65, 0.8))
        }
    }
}

fn build_game() -> Matching fails { anim.Error } {
        let (rig, set, _) = collection()?
        let w = Matching { set: move set }
        let body = w.anim.rigs.add(move rig)
        let e = w.ids.spawn()
        w.transform.add(e, sack.Transform3 {})
        w.anim.animator.add(e, anim.Animator { rig: body })
        w.matcher.add(e, anim.Matcher.for_entity(e))
        w
}

impl sack.Game for Matching {
    fn start(mut cx: sack.Ctx) -> Matching {
        build_game() catch { anim.Error { why } => { assert why == ""; Matching { set: anim.MotionSet.empty() } } }
    }
    fn fixed_update(mut w: Matching, mut cx: sack.Ctx) {
        System_for_follow(mut w, mut cx)
        anim.System_for_animate(mut w.anim, mut cx)
        anim.carry(mut cx, mut w.transform, w.anim.animator)
        System_for_feet(mut w, mut cx)
        anim.trail(mut cx, mut w.anim.animator, w.anim.rigs, w.transform)
        anim.System_for_skin(mut w.anim, mut cx)
    }
    fn draw(w: Matching, mut cx: sack.Ctx) { System_for_draw(w, mut cx) }
}
```
<!-- /motion-matching-program -->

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
    pub body: phys2.Body = phys2.Body.fixed()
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

/// Makes each new map solid, along the edge of its rock.
@derive(System)
fn harden(tile_map: sack.Store<worlds.TileMap>, mut chain: sack.Store<phys2.Chain>) {
    sack.read(tile_map) { e, map => if !chain.has(e) { chain.add(e, phys2.Chain.around(map.outlines(0))) } }
}

impl sack.Game for Hop {
    fn start(mut cx: sack.Ctx) -> Hop {
        let w = Hop {}
        w.worlds.add_set(cave())
        w
    }
    fn fixed_update(mut w: Hop, mut cx: sack.Ctx) {
        System_for_walk(mut w, mut cx)
        phys2.step(mut w.phys, mut w.transform, mut cx)
    }
    // `fixed_update` stands still behind a loading page, so whatever loads stands here.
    fn update(mut w: Hop, mut cx: sack.Ctx) {
        // It says yes once, when everything is in the world.
        if worlds.open_file(mut w, mut cx, LEVEL) { cx.camera.fit(math.Vec2.new(12.0, 6.0)) }
        worlds.System_for_build(mut w.worlds, mut cx)
        System_for_harden(mut w, mut cx)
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

A mistake in the file is a line in `cx.problems` with its place, and the level opens as soon as you save the file without it. The loading page of a game from `sack new` waits for the level by itself. The comment of [`engine/worlds`](../engine/worlds/package.blood) shows a whole level and how it is written, and `worlds.guide<Hop>()` lists what a level of your game can say. [`examples/hopper`](https://github.com/Stephanvs/Bloodsack/tree/main/examples/hopper) is a platformer made this way.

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

## 13. Several players in one window

Up to eight people play at one computer. The package `pages` has a page on which each presses a button to join, and `w.front.players()` says who is there. `input.of(p)` is what one of them does. `sack add pages` brings it.

People who stay together share one picture: `cx.camera.hold(places, margin: 4.0)` keeps all of them in it, as in [`examples/geese`](../examples/geese/geese.blood). People who go their own ways need a part of the window each. `split: true` divides it when a game begins. `views.edit(p)` is then the camera of one player, and `v.part(p)` builds what they see over their part. Somebody who plays alone has the whole window, with the same lines.

<!-- program: several -->
```blood
namespace guide.several

/// Whose dot it is.
@derive(Copy, sack.Component)
pub struct Dot { pub player: sack.Player, pub steps: u64 = 0 }

@derive(sack.Entity)
pub struct DotKind { pub transform: sack.Transform2, pub dot: Dot }

@derive(sack.World)
pub struct Dots {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub dot: sack.Store<Dot> = sack.Store.new()
    pub new_dots: sack.Spawns<DotKind> = sack.Spawns.new()
    pub front: pages.Front
}

/// A new game, with a dot for everybody who has joined.
fn fresh(move front: pages.Front) -> Dots {
    let w = Dots { front }
    for p in w.front.players() { w.new_dots.add(DotKind { transform: sack.Transform2.at(math.Vec2.new(0.0, p.number.to_f32() * 200.0)), dot: Dot { player: p } }) }
    w
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Dots, mut cx: sack.Ctx) }

/// Each dot hears only its own player.
@derive(System)
fn walk(mut transform: sack.Store<sack.Transform2>, mut dot: sack.Store<Dot>, input: sack.Input, time: sack.Time) {
    sack.both2(mut transform, mut dot) { _, mut t, mut d =>
        let way = input.of(d.player).move_dir()
        if way == math.Vec2.ZERO { return }
        t.pos = t.pos.add(way.scale(300.0 * time.dt))
        d.steps += 1
    }
}

/// Each camera follows its own dot. For somebody who plays alone it is `cx.camera`.
@derive(System)
fn follow(dot: sack.Store<Dot>, transform: sack.Store<sack.Transform2>, mut views: sack.Views) {
    sack.read2(dot, transform) { _, d, t => views.edit(d.player) { mut c => c.target = t.pos } }
}

/// The world is drawn once, whoever looks at it.
@derive(System)
fn paint(mut scene: sack.Scene, dot: sack.Store<Dot>, transform: sack.Store<sack.Transform2>) {
    for x in -20i64..=20 { scene.shape(sack.Shape2.circle(math.Vec2.new(x.to_f32() * 90.0, 100.0), 6.0)) }
    sack.read2(dot, transform) { _, d, t => scene.shape(sack.Shape2.circle(t.pos, 30.0), color: sack.PLAYER_COLORS[d.player.number]) }
}

impl sack.Game for Dots {
    fn start(mut cx: sack.Ctx) -> Dots { fresh(pages.Front.new()) }

    fn fixed_update(mut w: Dots, mut cx: sack.Ctx) {
        System_for_walk(mut w, mut cx)
        System_for_follow(w, mut cx)
    }

    fn update(mut w: Dots, mut cx: sack.Ctx) {
        let dots: Vec<(Dot, math.Vec2)> = []
        sack.read2(w.dot, w.transform) { _, d, t => dots.push((d, t.pos)) }
        // The end page has these words, and the buttons for another game and for the title.
        for d in dots { if d.0.steps >= 1200 { w.front.end("Player ${d.0.player.number + 1} has walked the farthest") } }
        let look = pages.Look { title: "Dots", players: 4, split: true, colors: sack.PLAYER_COLORS.to_vec() }
        let _ = w.front.show<()>(mut cx, look) { mut v =>
            for me in dots {
                v.part(me.0.player) { mut v =>
                    v.text("Steps ${me.0.steps}", at: .TopLeft)
                    // A name over everybody else, 40 above their middle. `v.camera()` is the camera of this part.
                    for d in dots { if d.0.player != me.0.player { v.over(gui.over2(v.camera(), d.1, 40.0)) { mut v => v.text("Player ${d.0.player.number + 1}") } } }
                }
            }
        }
        if w.front.begins() { w = fresh(w.front.take()) }
    }

    fn draw(w: Dots, mut cx: sack.Ctx) { System_for_paint(w, mut cx) }
}

/// Begins a game: the first player has the keyboard, and each other one a gamepad.
priv fn begun(players: u64) -> sack.Sim<Dots> {
    let t = sack.headless<Dots>()
    t.step(2)
    t.tap(.Enter)
    t.step(2)
    for n in 1..players { t.tap(.PadSouth, pad: n.to_u8()); t.step(2) }
    t.tap(.Enter)
    t.step(3)
    t
}

test "two players have two cameras, and only one of them walks" {
    let t = begun(2)
    t.send(.Stick { side: .Left, value: math.Vec2.X }, pad: 1)
    t.step(60)
    let v = t.scene.views
    assert v.len() == 2 && v[0].camera.pos.x == 0.0 && v[1].camera.pos.x > 250.0
    // Each sees the name of the other one, and not their own.
    assert t.shows("Steps 0") && t.shows("Steps 60") && t.shows("Player 1") && t.shows("Player 2") && t.problem_text() == ""
}

test "whoever walks long enough wins, and the next game begins anew" {
    let t = begun(2)
    t.send(.Stick { side: .Left, value: math.Vec2.X }, pad: 1)
    t.step(1300)
    assert t.world.front.page() == pages.Page.End && t.shows("Player 2 has walked the farthest")
    t.send(.Stick { side: .Left, value: math.Vec2.ZERO }, pad: 1)
    t.step(40)
    t.click("Again")
    t.step(3)
    assert t.world.front.playing() && t.shows("Steps 0") && !t.shows("Steps 1")
}

test "one player has the whole window" {
    let t = begun(1)
    t.hold(.D)
    t.step(60)
    assert t.scene.views.is_empty() && t.scene.camera.pos.x > 250.0 && t.shows("Steps 60")
}

test "Dots holds together" { assert sack.try_game<Dots>(players: 3) == "" }
```

To try it alone, start the game with `--players 2`. F7 hands the keyboard to the next player.

**In 3D** each player has a camera of their own, an entity with a `sack.Camera3 { player: p }`. `sack.look_through` finds the one of each part, and the rest of `draw` stays as it is. At most four can have a part. `sack.Mesh { model: HEAD, hidden_from: .Some(p) }` hides from a player what they would see of themselves in first person.

**What more players cost in 3D.** For two, the graphics card needs a tenth to two fifths more time than for one, and for four one and a half to three times as much. Drawing takes the processor up to twice as long for two, and two to three and a half times as long for four. Your own game runs once, however many look. If four are too slow, put fewer things that throw a shadow around the players. Each player has their own shadows of the sun, and with many things those grow the most. The numbers behind it are in the comment of [`engine/render`](../engine/render/package.blood).

A name over a thing in 3D takes the eye of that player too: `v.over(gui.over3(eye, v.camera(), at, 2.0))`, with an `eye` as `examples/skates` makes it.

[`examples/moles`](../examples/moles/moles.blood) is a whole game with a split window in 2D, and [`examples/skates`](../examples/skates/skates.blood) one in 3D.

## A frame layer of your own

An extra drawing pass is a layer of `render.Passes`, named after `platform.Native` in `main`. One service owns the plan, drawing, pipeline preparation and the loading picture. A layer that only draws forwards the other operations with `..`. Blood permits `..` only when the layer provides one service. A layer that also lends a Shelf or Easel explicitly forwards whichever frame operations it does not change. Both forms are here:

<!-- program: frame_layers -->
```blood
namespace guide.frame_layers

layer DrawingOnly: render.Passes needs { render.Passes, gpu.Driver } {
    fn list(mut plan: render.Plan) { render.Passes.list(mut plan) }
    fn run(mut g: gpu.Gpu, mut c: gpu.Commands, mut f: render.Frame) fails { gpu.Error } {
        render.Passes.run(mut g, mut c, mut f)?
    }
    ..
}

service Shelf { fn lend(); }
layer DrawingAndShelf: render.Passes, Shelf needs { render.Passes, gpu.Driver } {
    fn lend() {}
    fn list(mut plan: render.Plan) { render.Passes.list(mut plan) }
    fn run(mut g: gpu.Gpu, mut c: gpu.Commands, mut f: render.Frame) fails { gpu.Error } { render.Passes.run(mut g, mut c, mut f)? }
    fn prepare(mut p: render.Preparation) { render.Passes.prepare(mut p) }
    fn draw_loading(mut g: gpu.Gpu, mut c: gpu.Commands, mut f: render.Frame, target: gpu.Texture, clear: [f32; 4]) -> bool fails { gpu.Error } { render.Passes.draw_loading(mut g, mut c, mut f, target, clear)? }
}

test "the inventory reaches both kinds of layer" {
    provide { gpu.Memory, render.Engine, DrawingOnly, DrawingAndShelf } {
        let p = render.Preparation {}
        render.Passes.prepare(mut p)
        assert !p.wants.is_empty()
    }
}
```

Add the pass in `list`, draw the names it owns in `run`, and hand the others down. [The renderer's example](../engine/render/package.blood) is a complete vignette; [the ray example](../examples/rays_check/mirrors.blood) also declares its pipelines in `prepare`. Call `render.Passes.prepare(mut p)` there to keep the inventory below it.

Forwarding loading preserves the menu below the layer without consuming its loan or advancing frame history. Keep one downward frame service: the old separate `render.Prepares` and `render.Loading` services multiplied the compiler's work with every layer. [Migration examples](changes.md) show how to update an older pass.

A bundle's written member order does not order layers that provide the same service. Give every pass a name of its own. To replace another layer's pass, use `plan.replace("tone", "my tone", at: .Tone, reads: ["hdr"], writes: ["picture"])` in `list`, and draw `"my tone"` in `run`. The renderer applies replacements after every layer has listed, wherever their layers stand. Two replacements for the same pass stop the frame and name both; an absent source adds no pass and is noted once in `Renderer.problems`. Draw only your own pass names in `run` and forward the rest. [The ordering evidence](design/research/bundle-order.md) has the small compiler reproductions.

## What goes wrong, and what the message means

Run `blood check` after every edit, and not only `blood test`. A test checks what it reaches, and `blood check` checks everything. These are the mistakes that people and agents made most. The script checks that each one is still refused with this text.

### A plain struct in a store

<!-- refused: a store holds a component, and `guide.mistake.Speed` is not one: add `@derive(sack.Component)` to `Speed` -->
```blood
namespace guide.mistake

pub struct Speed { pub x: f32 = 0.0 }

@derive(sack.World)
pub struct Race { pub ids: sack.Entities = sack.Entities.new(), pub speed: sack.Store<Speed> = sack.Store.new() }
```

A struct in a `sack.Spawns` queue needs `@derive(sack.Entity)` in the same way. For a resource the message is `no impl of sack.Dump for ..`, and its hint tells you to write an `impl`. Put `@derive(sack.Dump)` on the struct instead.

### A world without entities

<!-- refused: a world needs one `sack.Entities` field: add `pub ids: sack.Entities = sack.Entities.new()` -->
```blood
namespace guide.mistake

@derive(sack.World)
pub struct Race { pub laps: u64 = 0 }
```

### A call to a system that has no derive

<!-- refused: unbound_name: System_for_drive -->
```blood
namespace guide.mistake

@derive(sack.World)
pub struct Race { pub ids: sack.Entities = sack.Entities.new(), pub laps: u64 = 0 }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Race, mut cx: sack.Ctx) }

fn drive(mut laps: u64) { laps += 1 }

impl sack.Game for Race {
    fn start(mut cx: sack.Ctx) -> Race { Race {} }
    fn fixed_update(mut w: Race, mut cx: sack.Ctx) { System_for_drive(mut w, mut cx) }
}
```

`System_for_drive` exists once `drive` has `@derive(System)`.

### The clock in a hook

<!-- refused: service_wiring -->
```blood
namespace guide.mistake

@derive(sack.World)
pub struct Race { pub ids: sack.Entities = sack.Entities.new(), pub began: u64 = 0 }

impl sack.Game for Race {
    fn start(mut cx: sack.Ctx) -> Race { Race {} }
    fn update(mut w: Race, mut cx: sack.Ctx) { w.began = std.sys.Clock.now() }
}
```

The hint tells you to add `needs { std.sys.Clock }`. A hook cannot have that, because a game is a function of its seed, its saves and its input. Use `cx.time.now` for the time and `cx.rng` for chance. What grew while nobody played is `cx.save.away()`, in seconds. A few functions of Blood, such as `std.perf.now_ns()`, pass `blood check` all the same. `sack check` finds them, and names the function and the line:

```
game/game.blood:101: `my_game.drop_stars` calls `std.perf.now_ns`, which reads a clock. Two runs with the same input can differ. Use `cx.time.now` or `cx.time.tick`
```

### The same store twice in one join

<!-- refused: argument 2 uses the same place argument 1 lends `mut` -->
```blood
namespace guide.mistake

@derive(Copy, sack.Component)
pub struct Speed { pub x: f32 = 0.0 }

fn slow(mut speed: sack.Store<Speed>) { sack.each2(mut speed, speed) { _, mut a, b => a.x -= b.x } }
```

`sack.each(mut speed)` is enough to change a store by its own values. To compare entities with each other, first copy what you need into a `Vec`.

### Other surprises

| What you see | Why |
|---|---|
| `no impl of std.Eq for view ..` | `store.get(e)` was compared, and the component has no `Eq`. Add it to the derives, or write `if s.get(e) is .Some(x) && x.n == 12` |
| Nothing happens after `new_things.add(..)` | The entity arrives when the hook returns. In a test, call `t.step(1)` or `sack.World.flush(mut t.world)` |
| Text that `update` writes never shows | Every picture starts empty, and only `draw` fills it. The terminal and `sack.try_game` say so |
| A press seems to be ignored in the first step after `t.tap(..)` | `update` runs after `fixed_update` of the same step |
| A hero seen from the side runs slower while W is held | `input.move_dir()` has a length of at most 1, for games seen from above. Take `input.move_side()` |
| A sprite fills the screen in a game in metres | One pixel is one unit. Write `scale: sack.pixels(48.0)` when 48 pixels make a metre |
| The mouse turns the camera only until it is at the edge of the window | Nothing holds it. Write `cursor: .Captured` in the `pages.Look`, or `cx.window.cursor = .Captured`, and read `input.pointer_delta()` |
| A listener hears an event one step late | Every hook hears it in its next run |
| `a + b` is refused for two vectors | Write `a.add(b)`, `a.sub(b)` and `a.scale(2.0)`. `blood map --sig 'math.Vec2*'` lists the rest |
| Two joins visit the same things in another order | A join follows the store with the fewest entities. Keep the id, and do not match two joins by their place |
| `the integer literal has no type` | Write `[30u64, 60]` or `let n: u64 = 30` |
| `sack.try_game` says that a field cannot be saved | Its type writes `sack.Dump` by hand. Add `save`, `load` and `shape`, or call `sack.try_game<G>(snapshots: false)` until it has them |

## See a game without a window

Windows and Linux can open a window. On a build server without a graphics card, or for an agent that needs a picture without opening one, use:

```sh
sack shot                                  # game.png after two seconds
sack shot --frames 600 --png wave.png      # after ten, in a file of your choice
sack shot --replay play.txt --at 12.5      # a moment of a recording
```

A new game stands still behind its title until somebody presses a button, so `sack shot` shows the title. `sack shot --replay play.txt` presses Play first. A recording can be written by hand: `down D`, `step 60`, `up D`. For a game with pages, put `opening 1` after its `seed` line, as the current `play.txt` does. That chooses the order in which the first page holds gameplay. Old recordings must be made again. `sack shot --help` lists the other switches.

2D and menus look as they do in a window. 3D is a sketch: everything stands in its place and has its size, its colour, its light and its shadow. There are no reflections, no fog and no smooth edges. A line on the console names what is missing, such as `not drawn: 3 cards, fog`, menus that it did not find, and a picture in which nothing shows. A pink square stands in for a file that is not there.

A test can keep such a picture, and then it notices when the game looks different. This is one, with its game:

<!-- file: engine/shot/shop_tests.blood -->
```blood
/// A shop over a small meadow, and a test that knows how it looks. The guide shows this file.
namespace shop

@derive(sack.World)
pub struct Shop {
    pub ids: sack.Entities = sack.Entities.new()
    pub ui: gui.Ui = gui.Ui.new()
}

impl sack.Game for Shop {
    fn start(mut cx: sack.Ctx) -> Shop { Shop {} }

    fn update(mut w: Shop, mut cx: sack.Ctx) {
        let _ = w.ui.show<str>(mut cx) { mut v =>
            v.col(at: .Center, w: .Px(320.0), surface: .Panel, gap: 8.0) { mut v =>
                v.heading("Seeds")
                for name in ["Wheat 3", "Carrot 5", "Pumpkin 9"] { v.button(name, name.clone()) }
            }
        }
    }

    fn draw(w: Shop, mut cx: sack.Ctx) {
        cx.scene.background = sack.Color.rgb(0.35, 0.6, 0.3)
        cx.scene.shape(sack.Shape2.circle(math.Vec2.new(-420.0, 180.0), 60.0), color: sack.Color.YELLOW)
    }
}

test "the shop looks as it did" {
    let t: sack.Sim<Shop> = sack.headless()
    t.step(60)
    let told = provide { std.sys.Host } { shot.of(t, t.world.ui).check("engine/shot/shots/shop.png") }
    assert told == ""
}
```

The first run writes `shop.png` and fails, so that somebody looks at it. When the game looks different later, the message says how many pixels differ and where. `shop.new.png` beside it is the new picture, and `shop.diff.png` shows the places in red. If the new one is right, rename it to `shop.png`. A game without a `gui.Ui` writes `shot.plain(t)`.

In a project of your own, `sack add shot` names the package in `game/package.blood` and prints such a test for your game. Two things are different there. **A game with pages stands still behind its title, so the test presses Play first**, and its UI is `t.world.front.ui`. And a test has no files unless you give it some, so without `files` every picture from a file is pink:

```text
let t = sack.headless<World>(files: headless.files()?)
t.step(5)
t.tap(.Enter)        // Play
t.step(60)
assert shot.of(t, t.world.front.ui).check("game/shots/play.png") == ""
```

Both `headless.files` and `shot` read the disk, so these lines stand in `provide { std.sys.Host } { .. }`. `blood test --show-output` prints a long answer whole.

## Find out what a game does

| Question | Answer |
|---|---|
| Which system reads and writes what, and in which order? | `sack.design<G>().table()` |
| What is in the world now? | `sack.brief(t.world)`, one line for each entity, without default values |
| Are two runs equal? | `a.dump() == b.dump()` |
| Why does this thing not do what I think? | `sack run --inspect`, and a click on it. The panel shows its values, which system changed them in the last step, which ran and left them alone, and which did not run |
| Where does my code think that something is? | `scene.line3(a, b)` in a system that draws in 3D, or `debug.arrow(t.pos, f.goal)` in any system that takes `mut debug: sack.Debug`, in 2D and in 3D. `sack run --show nav,phys3` draws what these packages know. A packed game has nothing of it |
| Which system takes how long, and how much memory? | `sack profile` plays the game without a window, with random input, and prints a table. `sack profile --replay run.txt` plays a recording. `sack run --profile` shows the costliest systems over the game, and F8 hides them |
| Did I forget to call a system? | `sack check` |
| Can this level be finished, and where do players get stuck? | `sack play`. It plays by itself and keeps the run that won |

An offscreen inspector can take recorded panel input with `--hand`. For a game with pages, this recording also needs `opening 1`; driving only the inspector does not change the game's opening order. Save this as `hand.txt`:

```text
sack recording 1
seed 1
opening 1
step 15
tap F2
step 1
```

`sack run --inspect --offscreen --replay play.txt --hand hand.txt --png inspect.png` gives gameplay the first recording and the inspector the second. F2 stops the inspector, and the run ends with `hand.txt`.

With `sack run --inspect`, press **Stop** and choose a thing to move it. Drag an
arrow or plane handle, or use the arrow keys to nudge. **Local axes** follows a
3D thing's rotation. **Turn** rotates a thing around the chosen axis. Hold Shift to snap to **Grid**
or **Degrees**. Escape cancels a drag; Ctrl+Z and Ctrl+Y undo and redo. A second
click at the same place chooses the thing behind it, within that player's view.
The panel shows the parent chain; moving a child changes its local offset.
In 3D, click the red, green or blue Turn ring to choose X, Y or Z. Selected
model bounds shine faintly where another model hides them.
Game time and physics stay stopped. **Go** or **Step** applies the changes as
recorded input, teleports moved physics bodies, and ends this undo list.

Type **Position**, **Turn (degrees)** and **Scale**, then **Apply numbers**.
Idle numbers show at most three decimals; untouched values and **Copy code** stay
exact. Scale changes uniform `Transform3.scale` or **Picture scale** for a
`Sprite`. Colliders keep their size.

A `.level` loaded with `worlds.open_file` shows its filename. **Review changes**
shows old and new lines; **Save level** writes the selected file. Comments,
spacing, line endings and unrelated placements stay as they were. Child changes
save local offsets; prefab changes write an override on that instance. Only
edits you made are saved, never positions changed by the running game.

**Undo** after saving makes the draft dirty again and leaves disk alone.
**Reload and restart** discards that file's unsaved changes and starts new
history. Save the changes to another level before restarting. A changed, missing
or read-only original refuses Save and keeps your draft; **Save copy** writes a
new `level-copy-#.level` in the recording folder. **Copy level file** copies the
whole file with your changes. Code-made things and inline levels still offer
**Copy code** for the exact transform or local offset. Their code is not rewritten.

**Build level** lists the loaded level's declared kinds, with their comments and
a search. Choose a file and kind, confirm any marked required values, then
**Place on grid** and click the picture. Hold Shift to place several; Escape
stops. In 2D the pointer gives the place; in 3D it meets a model's bounds or the
ground plane. A new placement follows the last of its kind, using its writing
style, or goes at the end of the file.

**Duplicate** or Ctrl+D copies every authored value, including pending pose
edits. **Delete...** names the things that go too; selecting an internal prefab
member deletes its whole instance. Undo restores components, children and links
without advancing physics. **Adopt selected thing** uses the declared kind's
current writable values; its code spawn still needs removing in code before
restart. Structural changes join the same guarded source review and Save.

Streamed levels, cached 3D terrain and unknown outside ownership refuse deletion
by name and suggest editing the file and restarting. Effects support structural
authoring: deleting an emitter's owner ends it, and Undo brings it back. The
inspector's descriptions and previews stay out of the game's saved shape.

In **Effects**, the inspector lists effects learned with `stage.learn(my_effect())`. Type, use Up/Down, or drag to tune rates, ranges and colour stops. Invalid text keeps the last good effect. Numbers show at most three decimals when idle; untouched values and exported Blood stay exact. Colour rows show linear RGB and an editable sRGB hex value. Revert appears for changed rows. Copy and Save export only changed lines for the original `fx.Emitter`. Real numeric changes follow Back, ordinary desktop replay and snapshots. Browser playback currently refuses changed-effect recordings, changed-effect snapshots and deletion of active GPU effect owners by name. The preview loops after a half-second pause and waits with a stopped game; it has its own stage and consumes no game seeds or particle budget. Layout, shapes, forces and looks stay fixed.

A call that makes no sense, such as a kick for a body that is gone, changes nothing and leaves a line. The terminal prints it once, with the package and the step. A test sees the lines of all packages at once, and that a file is missing when it has `files`:

`assert t.problem_text() == ""`

`sack.try_game` does that too. A system of your own adds a line with `mut problems: sack.Problems` and `problems.note("game", "the door has no key")`.

## The checks of a game

One command runs them all in a project that `sack new` made. `sack check examples/my_game` does the same for a package somewhere else.

```sh
sack check
```

```
ok: everything compiles
ok: 4 tests pass
ok: `World` depends on the seed, the saves and the input alone. The compiler proves that, except for `image.image_try_write_out_u8`, `image.png_decode_frame_into`, `image.png.inflate_rows_into`, `image.tiff_check_chain`, which come with Blood. Somebody has read them
ok: a hook calls every system, 4 systems in all
ok: 1 file that the source names is in the asset folder
ok: all is well
```

| Line | What it means |
|---|---|
| `everything compiles` | `blood check` passes, also for what no test reaches |
| `4 tests pass` | `blood test` ran them, with `sack.try_game` among them. `sack check --quick` runs only those that play the game |
| `a hook calls every system` | No function with `@derive(System)` is forgotten. For a module that the game names in its `package.blood`, a note lists the systems that it does not call |
| `1 file that the source names ..` | Every picture, sound, model and other `sack.Asset` that the game names lies in `assets` |
| `note: in .. nothing shows` | Somebody has played the game for a moment without a window, and the picture has one colour, or none of the models is in it. The line says where the camera is and where the first thing is |
| `note: in ..` | What the inspector cannot change in a component, and why. That is no mistake |
| `depends on the seed, ..` | No hook can reach a clock, a counter or a thread, on any path. The compiler proves that for a test that plays the game, so the game needs one. It names what it cannot prove and a person has read, as here for a game that loads pictures itself |

It ends with 0 when all is well, and with 1 when there is something to correct. Each complaint says where it is and what to do.

## Text and font assets

Put a licensed `.ttf` or `.otf` in `assets/fonts/menu.otf` and add its notice
to the game's `THIRD_PARTY.md`. The built-in fonts cover Latin, Greek,
Cyrillic and Hebrew; CJK coverage is a game asset. A `.woff2` must be
unpacked first. Desktop and browser use the same file and game code.

<!-- program: menu_font -->
```blood
namespace guide.menu_font

const MENU_FONT: sack.Asset = sack.Asset { path: "fonts/menu.otf" }

@derive(sack.World)
pub struct Menu { pub ids: sack.Entities = sack.Entities.new(), pub ui: gui.Ui = gui.Ui.new() }

impl sack.Game for Menu {
    fn start(mut _cx: sack.Ctx) -> Menu { Menu {} }
    fn update(mut w: Menu, mut cx: sack.Ctx) {
        // Before the menu is shown, and also while the game is paused.
        let ready = w.ui.load_font(mut cx.files, MENU_FONT)
        let _ = w.ui.show<()>(mut cx) { mut v => v.plain(if ready { "开始游戏" } else { "Loading the font" }) }
    }
}

test "the menu shows its own letters until the font is there" {
    let t = sack.headless<Menu>()
    t.step(3)
    assert t.world.ui.problems().is_empty()
}
```

In a game with the finished pages, call `w.front.ui.load_font` before `w.front.show`. The call adds a fallback
for characters the other fonts lack. To replace a face, use
`ui.load_font(mut cx.files, MENU_FONT, .Some(.Title))` or `.Some(.Text)`.
Keep calling it in `update`: an unchanged file is neither parsed nor hashed
again. The return is false while it is on its way or refused; a missing or
broken font is named with its path in `cx.problems`, and the built-in letters
still work. Show a short loading message with them until the CJK font is
ready. A corrected file is retried through the normal file-loading path.

Readiness stays beside the UI's decoded fonts, outside snapshots. A restored
UI reuses its fonts, and a fresh UI decodes a restored file once. Do not save
a separate `font_loaded` flag in the world. The file is fetched by the browser
and copied with the other assets by `sack build --web` and `sack pack`.
If the game already owns bytes, `ui.add_font` and `ui.set_font` remain available.

Adjacent kana voice marks and modern Hangul components select their composed
glyph where a font has it. Text values and byte offsets stay as supplied;
copying and editing keep the original Unicode spelling and move by grapheme.
Wrapping follows Unicode 16.0 UAX #14. Strict Japanese locale tailoring and
dictionary line breaking are outside the current text layout support.

Normal GUI fields show an input method's selected clause without committing
its preview. The preview replaces selected text on screen, and cancelling
keeps that text. Desktop and browser hosts place candidates by the painted
caret, including the field's horizontal scroll and the display's scale.
Custom hosts can send `gui.Event.ComposeRange { start, length }` after
`Compose`, in Unicode scalars, and use `ui.caret()` for their candidate area.

## Menus that are read aloud

The pages can read themselves aloud with the voice of Windows. The player's settings have `Read aloud` and its speed. F6 turns it on and reads the screen again; holding F6 for a second turns it off. A running screen reader turns it on by default. A host without a voice stays silent.

A number that changes by itself says nothing. At the moment that matters, write `cx.speech.say("Ten seconds left")`. For one of several players, add `player: p`. A silent test turns it on with `t.cx.wish(sack.Wishes { aloud: .Always })` and reads the lines with `t.said()`. The settings and the voice never change a fixed step or a recording.

The owner can listen with `blood run aloud.main`. It reads a page, moves the focus three times and shows a toast. This command makes sound and is for the owner to run.
